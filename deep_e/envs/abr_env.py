"""
ABR Streaming Environment for Deep-E Framework.

A Gymnasium-compatible environment for Adaptive Bitrate streaming simulation
with thermal awareness. The environment integrates:
- Network simulation (Fjord5G-inspired throughput traces)
- Thermal dynamics (RC model with Heating Wall)
- Power consumption (decoder, radio, leakage)

State Space (Section 4):
S_deep_e = S_std ∪ {τ_dec, dT/dt, SoC_bat}

Where S_std includes throughput history, buffer level, and chunk information.
The augmented state enables the agent to anticipate thermal issues.
"""

import gymnasium as gym
from gymnasium import spaces
import numpy as np
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from deep_e.config import Config, get_config, NetworkConfig
from deep_e.thermal_model import ThermalModel, ThermalState
from deep_e.power_model import PowerModel, PowerBreakdown
from deep_e.network_simulator import NetworkSimulator, NetworkState
from deep_e.fjord5g_traces import Fjord5GNetworkSimulator, generate_fjord5g_trace


@dataclass
class ABREnvConfig:
    """Configuration for ABR environment."""
    # Episode settings
    max_steps: int = 500
    video_length: int = 300  # Total chunks
    chunk_duration: float = 4.0  # Seconds per chunk
    
    # Buffer settings
    buffer_max: float = 30.0  # Maximum buffer (seconds)
    buffer_target: float = 15.0  # Target buffer level
    
    # Thermal settings
    T_shutdown: float = 70.0  # Thermal shutdown threshold
    
    # Reward weights (from Section 4)
    quality_weight: float = 1.0
    rebuffer_penalty: float = 4.3
    smoothness_penalty: float = 1.0
    power_weight: float = 0.1
    heating_wall_penalty: float = 10.0
    
    # Observation settings
    history_length: int = 8  # Throughput history window


class ABREnv(gym.Env):
    """
    Gymnasium environment for thermal-aware ABR streaming.
    
    The agent selects video bitrate for each chunk. The environment simulates:
    1. Network download (success/failure, download time)
    2. Buffer dynamics (accumulation, playback)
    3. Thermal response (temperature rise from decode + radio power)
    4. Power consumption (including exponential leakage)
    
    Episode ends when:
    - Thermal shutdown (T > 70°C)
    - Video complete
    - Max steps reached
    
    Reward balances:
    - Video quality (higher bitrate = better)
    - Rebuffering penalty (stalls are heavily penalized)
    - Power efficiency (thermal penalty, especially above Heating Wall)
    """
    
    metadata = {"render_modes": ["human", "rgb_array"]}
    
    def __init__(
        self,
        config: Optional[Config] = None,
        env_config: Optional[ABREnvConfig] = None,
        render_mode: Optional[str] = None,
        seed: Optional[int] = None,
        use_fjord5g: bool = False,
    ):
        """
        Initialize ABR environment.
        
        Args:
            config: Deep-E framework configuration
            env_config: Environment-specific settings
            render_mode: Gymnasium render mode
            seed: Random seed
            use_fjord5g: Use Fjord5G realistic traces instead of random walk
        """
        super().__init__()
        
        self.config = config or get_config()
        self.env_config = env_config or ABREnvConfig()
        self.render_mode = render_mode
        self.use_fjord5g = use_fjord5g
        
        # Initialize components
        self.thermal_model = ThermalModel(
            device_profile=self.config.device,
            thermal_config=self.config.thermal,
        )
        self.power_model = PowerModel(
            power_config=self.config.power,
            thermal_config=self.config.thermal,
        )
        
        # Use Fjord5G traces for realistic network simulation
        if use_fjord5g:
            self.network = Fjord5GNetworkSimulator(seed=seed)
        else:
            self.network = NetworkSimulator(
                config=self.config.network,
                seed=seed,
            )
        
        # Available bitrates (Mbps)
        self.bitrates = self.config.network.bitrates
        self.n_bitrates = len(self.bitrates)
        
        # Action space: discrete choice of bitrate index
        self.action_space = spaces.Discrete(self.n_bitrates)
        
        # Observation space: augmented state vector
        # [throughput_history(8), buffer_level, chunks_remaining, 
        #  last_bitrate, tau_dec, dT_dt, soc_bat, temperature]
        obs_dim = (
            self.env_config.history_length  # Throughput history
            + 1  # Buffer level (normalized)
            + 1  # Chunks remaining (normalized)
            + 1  # Last bitrate index (normalized)
            + 1  # Decoding time (τ_dec)
            + 1  # Thermal derivative (dT/dt)
            + 1  # Battery SoC
            + 1  # Temperature (normalized)
        )
        
        self.observation_space = spaces.Box(
            low=-np.inf,
            high=np.inf,
            shape=(obs_dim,),
            dtype=np.float32,
        )
        
        # State tracking
        self._reset_state()
        
    def _reset_state(self):
        """Reset internal state variables."""
        self.step_count = 0
        self.chunks_downloaded = 0
        self.buffer_level = 0.0
        self.last_bitrate_idx = 0
        self.last_decode_time = 0.0
        self.battery_soc = 1.0  # Start fully charged
        self.throughput_history: List[float] = []
        self.total_rebuffer_time = 0.0
        self.quality_history: List[float] = []
        self.thermal_history: List[ThermalState] = []
        self.power_history: List[PowerBreakdown] = []
        
    def reset(
        self,
        seed: Optional[int] = None,
        options: Optional[Dict[str, Any]] = None,
    ) -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        Reset environment to initial state.
        
        Returns:
            observation: Initial observation
            info: Additional information
        """
        super().reset(seed=seed)
        
        # Reset all components
        self._reset_state()
        self.thermal_model.reset()
        self.network.reset()
        
        # Initialize throughput history
        self.throughput_history = self.network.get_throughput_history(
            n_steps=self.env_config.history_length
        )
        
        # Get initial observation
        obs = self._get_observation()
        info = self._get_info()
        
        return obs, info
    
    def step(
        self,
        action: int,
    ) -> Tuple[np.ndarray, float, bool, bool, Dict[str, Any]]:
        """
        Execute one environment step.
        
        The step consists of:
        1. Select bitrate based on action
        2. Simulate chunk download
        3. Update buffer (add downloaded, subtract playback)
        4. Update thermal state based on power consumption
        5. Compute reward
        
        Args:
            action: Bitrate index to select
            
        Returns:
            observation: New state
            reward: Step reward
            terminated: Episode ended (shutdown, complete)
            truncated: Episode truncated (max steps)
            info: Additional information
        """
        self.step_count += 1
        
        # Get selected bitrate
        bitrate = self.bitrates[action]
        chunk_size_mb = bitrate * self.env_config.chunk_duration / 8
        
        # Simulate network step
        network_state = self.network.step()
        throughput = network_state.throughput
        
        # Update throughput history
        self.throughput_history.append(throughput)
        if len(self.throughput_history) > self.env_config.history_length:
            self.throughput_history.pop(0)
        
        # Calculate download time
        if throughput > 0:
            download_time = chunk_size_mb * 8 / throughput
        else:
            download_time = float('inf')
        
        # Simulate decoding time (proxy for CPU load)
        # Higher bitrate = longer decode time
        decode_time = 0.1 + 0.05 * (action / self.n_bitrates)
        self.last_decode_time = decode_time
        
        # Calculate power consumption
        thermal_state = self.thermal_model.get_state()
        power = self.power_model.compute_total_power(
            bitrate=bitrate,
            temperature=thermal_state.T_soc,
            is_downloading=True,
            throughput=throughput,
        )
        self.power_history.append(power)
        
        # Update thermal state
        thermal_state = self.thermal_model.step(power.P_total)
        self.thermal_history.append(thermal_state)
        
        # Update battery
        # Drain proportional to power (simplified model)
        battery_drain = power.P_total * self.env_config.chunk_duration / 3600 / 15  # ~15Wh battery
        self.battery_soc = max(0.0, self.battery_soc - battery_drain)
        
        # Buffer dynamics
        rebuffer_time = 0.0
        
        if download_time <= self.buffer_level + self.env_config.chunk_duration:
            # Successful download within buffer runway
            self.chunks_downloaded += 1
            
            # Buffer consumed during download
            buffer_consumed = min(download_time, self.buffer_level)
            self.buffer_level -= buffer_consumed
            
            # Check for rebuffering (download took longer than buffer)
            if download_time > buffer_consumed:
                rebuffer_time = download_time - buffer_consumed
                self.total_rebuffer_time += rebuffer_time
            
            # Add chunk to buffer
            self.buffer_level += self.env_config.chunk_duration
            self.buffer_level = min(self.buffer_level, self.env_config.buffer_max)
        else:
            # Download failed / stalled - cap rebuffer at chunk duration
            rebuffer_time = min(download_time - self.buffer_level, self.env_config.chunk_duration * 2)
            self.buffer_level = 0.0
            self.total_rebuffer_time += rebuffer_time
        
        # Track quality
        self.quality_history.append(bitrate)
        quality_switch = abs(action - self.last_bitrate_idx)
        self.last_bitrate_idx = action
        
        # Compute reward (Section 4)
        reward = self._compute_reward(
            bitrate=bitrate,
            rebuffer_time=rebuffer_time,
            quality_switch=quality_switch,
            power=power,
            thermal_state=thermal_state,
        )
        
        # Check termination conditions
        terminated = False
        truncated = False
        termination_reason = None
        
        # Thermal shutdown
        if thermal_state.T_soc >= self.env_config.T_shutdown:
            terminated = True
            termination_reason = "thermal_shutdown"
        
        # Video complete
        if self.chunks_downloaded >= self.env_config.video_length:
            terminated = True
            termination_reason = "video_complete"
        
        # Max steps
        if self.step_count >= self.env_config.max_steps:
            truncated = True
            termination_reason = "max_steps"
        
        # Battery depleted
        if self.battery_soc <= 0.0:
            terminated = True
            termination_reason = "battery_depleted"
        
        obs = self._get_observation()
        info = self._get_info()
        info["termination_reason"] = termination_reason
        
        return obs, reward, terminated, truncated, info
    
    def _compute_reward(
        self,
        bitrate: float,
        rebuffer_time: float,
        quality_switch: int,
        power: PowerBreakdown,
        thermal_state: ThermalState,
    ) -> float:
        """
        Compute step reward.
        
        Reward function from Section 4:
        R = quality - λ×rebuffer - smoothness - μ(E)×σ×P_total - wall_penalty
        
        Args:
            bitrate: Selected bitrate (Mbps)
            rebuffer_time: Time spent in rebuffering (s)
            quality_switch: Magnitude of quality change
            power: Power breakdown
            thermal_state: Current thermal state
            
        Returns:
            Scalar reward
        """
        cfg = self.env_config
        
        # Quality term: log utility (diminishing returns)
        quality = cfg.quality_weight * np.log(bitrate + 1)
        
        # Rebuffer penalty: heavy penalty for stalls
        rebuffer = cfg.rebuffer_penalty * rebuffer_time
        
        # Smoothness penalty: penalize quality switches
        smoothness = cfg.smoothness_penalty * quality_switch * 0.1
        
        # Power penalty: modulated by battery and device sigma
        # μ(E_t) increases as battery depletes
        mu_E = cfg.power_weight * (2.0 - self.battery_soc)  # Higher when low battery
        sigma = self.config.device.sigma  # ATS scaling factor
        power_penalty = mu_E * sigma * power.P_total * 0.1
        
        # Heating Wall penalty: extra penalty above 60°C
        wall_penalty = 0.0
        T_wall = self.config.thermal.T_heating_wall
        if thermal_state.T_soc > T_wall:
            wall_penalty = cfg.heating_wall_penalty * (thermal_state.T_soc - T_wall) / 10.0
        
        # Combine terms
        reward = quality - rebuffer - smoothness - power_penalty - wall_penalty
        
        return reward
    
    def _get_observation(self) -> np.ndarray:
        """
        Construct observation vector.
        
        Observation includes:
        - Throughput history (normalized)
        - Buffer level (normalized)
        - Chunks remaining (normalized)
        - Last bitrate index (normalized)
        - Decoding time (τ_dec)
        - Thermal derivative (dT/dt)
        - Battery SoC
        - Temperature (normalized)
        """
        thermal_state = self.thermal_model.get_state()
        
        # Normalize throughput history
        # Mean ~50 Mbps, std ~20 Mbps, normalize to roughly [-2, 2]
        throughput_norm = [
            (t - 50.0) / 25.0 for t in self.throughput_history
        ]
        
        # Pad if needed
        while len(throughput_norm) < self.env_config.history_length:
            throughput_norm.insert(0, 0.0)
        
        obs = np.array([
            *throughput_norm,
            self.buffer_level / self.env_config.buffer_max,  # [0, 1]
            (self.env_config.video_length - self.chunks_downloaded) / self.env_config.video_length,
            self.last_bitrate_idx / (self.n_bitrates - 1),  # [0, 1]
            self.last_decode_time,  # Raw decode time
            thermal_state.dT_dt,  # Raw thermal derivative
            self.battery_soc,  # [0, 1]
            (thermal_state.T_soc - 25.0) / 45.0,  # Normalize from [25, 70] to [0, 1]
        ], dtype=np.float32)
        
        return obs
    
    def _get_info(self) -> Dict[str, Any]:
        """Get additional episode information."""
        thermal_state = self.thermal_model.get_state()
        
        return {
            "step": self.step_count,
            "chunks_downloaded": self.chunks_downloaded,
            "buffer_level": self.buffer_level,
            "temperature": thermal_state.T_soc,
            "dT_dt": thermal_state.dT_dt,
            "thermal_class": self.thermal_model.get_thermal_class(),
            "battery_soc": self.battery_soc,
            "total_rebuffer_time": self.total_rebuffer_time,
            "mean_quality": np.mean(self.quality_history) if self.quality_history else 0.0,
        }
    
    def get_survival_time(self) -> float:
        """Get episode survival time in simulation seconds."""
        return self.step_count * self.env_config.chunk_duration
    
    def get_metrics(self) -> Dict[str, float]:
        """Get comprehensive episode metrics."""
        thermal_temps = [t.T_soc for t in self.thermal_history]
        
        return {
            "survival_steps": self.step_count,
            "survival_time_s": self.get_survival_time(),
            "chunks_downloaded": self.chunks_downloaded,
            "mean_quality_mbps": np.mean(self.quality_history) if self.quality_history else 0.0,
            "total_rebuffer_s": self.total_rebuffer_time,
            "mean_temperature": np.mean(thermal_temps) if thermal_temps else 25.0,
            "max_temperature": max(thermal_temps) if thermal_temps else 25.0,
            "final_battery_soc": self.battery_soc,
            "heating_wall_violations": sum(1 for t in thermal_temps if t > 60.0),
        }
    
    def render(self):
        """Render current state (placeholder)."""
        if self.render_mode == "human":
            thermal_state = self.thermal_model.get_state()
            print(f"Step {self.step_count}: "
                  f"T={thermal_state.T_soc:.1f}°C, "
                  f"dT/dt={thermal_state.dT_dt:.2f}°C/s, "
                  f"Buffer={self.buffer_level:.1f}s, "
                  f"Quality={self.quality_history[-1]:.2f}Mbps" if self.quality_history else "N/A")
    
    def close(self):
        """Clean up resources."""
        pass


# Register environment with Gymnasium
gym.register(
    id="ABRStreaming-v0",
    entry_point="deep_e.envs.abr_env:ABREnv",
)
