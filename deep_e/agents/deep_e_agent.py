"""
Deep-E Agent Implementation.

Deep-E is the core contribution: a hardware-aware neural ABR agent that
uses thermal telemetry (dT/dt) for anticipatory control.

Key innovations (Section 4):
1. Augmented state space: S_deep_e = S_std ∪ {τ_dec, dT/dt, SoC_bat}
2. Pointwise GRU architecture (128 units, ARM NEON compatible)
3. Thermal derivative (dT/dt) as early warning for Heating Wall
4. Adaptive Thermal Scaling (ATS) for different form factors

The agent proactively throttles bitrate when it detects rising temperature,
preventing thermal runaway before it occurs.
"""

from typing import Any, Dict, List, Optional, Tuple
import numpy as np

try:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

from deep_e.agents.base_agent import BaseAgent


class DeepEAgent(BaseAgent):
    """
    Deep-E Hardware-Aware ABR Agent.
    
    Uses a Pointwise GRU neural network to select bitrate based on
    both network features AND thermal telemetry. The key insight is
    using dT/dt (thermal derivative) to anticipate thermal issues.
    
    Architecture:
    - Input: Augmented state vector (throughput, buffer, thermal, battery)
    - GRU: 128 hidden units (chosen over LSTM for 25% fewer params)
    - Output: Policy π(a|s) over bitrate actions
    
    The "Pointwise" design uses vector operations compatible with
    ARM NEON instructions for efficient mobile execution.
    """
    
    def __init__(
        self,
        bitrates: List[float],
        hidden_size: int = 128,
        history_length: int = 8,
        sigma: float = 1.0,
        use_neural: bool = True,
    ):
        """
        Initialize Deep-E agent.
        
        Args:
            bitrates: Available bitrate options (Mbps)
            hidden_size: GRU hidden state size (paper: 128)
            history_length: Throughput history window
            sigma: ATS scaling factor for current device
            use_neural: Use neural network (False = heuristic fallback)
        """
        super().__init__(bitrates=bitrates, name="Deep-E")
        
        self.hidden_size = hidden_size
        self.history_length = history_length
        self.sigma = sigma  # Adaptive Thermal Scaling factor
        self.use_neural = use_neural and TORCH_AVAILABLE
        
        # Observation dimensions
        # [throughput_history(8), buffer, chunks_rem, last_br, 
        #  tau_dec, dT_dt, soc_bat, temperature]
        self.obs_dim = history_length + 7
        
        if self.use_neural:
            self._init_neural_network()
        else:
            self._init_heuristic_params()
        
        # Hidden state for GRU
        self.hidden_state: Optional[torch.Tensor] = None
        
        # Thermal control parameters
        self.T_warning = 50.0   # Start being careful
        self.T_cautious = 55.0  # Be conservative
        self.T_critical = 60.0  # Emergency throttle
        
        # dT/dt thresholds for anticipatory control
        self.dT_dt_warning = 0.5   # °C/s - heating up
        self.dT_dt_critical = 1.0  # °C/s - rapid heating
        
    def _init_neural_network(self):
        """Initialize Pointwise GRU network."""
        self.network = DeepENetwork(
            obs_dim=self.obs_dim,
            n_actions=self.n_actions,
            hidden_size=self.hidden_size,
        )
        
        # Initialize with sensible weights
        self.network.apply(self._init_weights)
        
    def _init_weights(self, module):
        """Initialize network weights."""
        if isinstance(module, (nn.Linear, nn.GRU)):
            if hasattr(module, 'weight'):
                nn.init.orthogonal_(module.weight, gain=0.01)
            if hasattr(module, 'bias') and module.bias is not None:
                nn.init.zeros_(module.bias)
    
    def _init_heuristic_params(self):
        """Initialize heuristic policy parameters."""
        self.network = None
        
    def select_action(
        self,
        observation: np.ndarray,
        info: Optional[Dict[str, Any]] = None,
        deterministic: bool = False,
    ) -> int:
        """
        Select bitrate using Deep-E policy.
        
        The key difference from BOLA/Pensieve is using dT/dt and
        temperature to modulate aggressiveness:
        
        1. If dT/dt > threshold: Device is heating up rapidly
           → Reduce bitrate proactively (Anticipatory Control)
        
        2. If T > T_warning: Approaching thermal limits
           → Cap maximum bitrate (Thermal Capping)
        
        3. ATS: Scale penalty by device σ factor
        
        Args:
            observation: Environment observation
            info: Additional info
            deterministic: Whether to use greedy action
            
        Returns:
            Selected bitrate index
        """
        if self.use_neural:
            return self._select_action_neural(observation, deterministic)
        else:
            return self._select_action_heuristic(observation, info)
    
    def _select_action_neural(
        self,
        observation: np.ndarray,
        deterministic: bool = False,
    ) -> int:
        """Select action using neural network."""
        with torch.no_grad():
            obs_tensor = torch.FloatTensor(observation).unsqueeze(0)
            
            # Forward pass through GRU
            action_probs, self.hidden_state = self.network(
                obs_tensor,
                self.hidden_state,
            )
            
            # Apply thermal modulation
            action_probs = self._apply_thermal_modulation(
                action_probs,
                observation,
            )
            
            if deterministic:
                action = torch.argmax(action_probs, dim=1).item()
            else:
                # Sample from distribution
                dist = torch.distributions.Categorical(action_probs)
                action = dist.sample().item()
        
        return int(action)
    
    def _select_action_heuristic(
        self,
        observation: np.ndarray,
        info: Optional[Dict[str, Any]] = None,
    ) -> int:
        """
        Heuristic Deep-E policy (no neural network).
        
        Demonstrates the core insight: thermal-aware bitrate selection.
        """
        # Extract features
        throughput_history = observation[:self.history_length]
        buffer_normalized = observation[8]
        last_bitrate_idx = int(observation[10] * (self.n_actions - 1))
        tau_dec = observation[11]
        dT_dt = observation[12]
        soc_bat = observation[13]
        temp_normalized = observation[14]
        
        # Denormalize
        throughput_mbps = np.mean(throughput_history) * 25.0 + 50.0
        buffer_level = buffer_normalized * 30.0
        temperature = temp_normalized * 45.0 + 25.0
        
        # Base action: network-aware selection (like Pensieve)
        base_action = self._compute_network_action(
            throughput_mbps,
            buffer_level,
            last_bitrate_idx,
        )
        
        # === ANTICIPATORY CONTROL ===
        # Use dT/dt to predict future thermal state
        
        # Thermal throttling factor [0, 1]
        thermal_factor = 1.0
        
        # 1. Temperature-based throttling
        if temperature > self.T_critical:
            thermal_factor = 0.3  # Emergency: only lowest bitrates
        elif temperature > self.T_cautious:
            thermal_factor = 0.5  # Conservative
        elif temperature > self.T_warning:
            thermal_factor = 0.7  # Careful
        
        # 2. Derivative-based anticipation (KEY INSIGHT)
        # If temperature is rising rapidly, throttle BEFORE hitting limit
        if dT_dt > self.dT_dt_critical:
            thermal_factor *= 0.5  # Rapid heating: aggressive throttle
        elif dT_dt > self.dT_dt_warning:
            thermal_factor *= 0.7  # Moderate heating: cautious
        
        # 3. Battery-aware modulation
        # Low battery = more conservative (μ(E_t) in paper)
        if soc_bat < 0.2:
            thermal_factor *= 0.7
        elif soc_bat < 0.5:
            thermal_factor *= 0.9
        
        # 4. Apply ATS scaling (σ_device)
        # Higher σ = more conservative (e.g., foldable folded)
        thermal_factor *= (1.0 / self.sigma)
        
        # Compute maximum allowed action
        max_action = int((self.n_actions - 1) * thermal_factor)
        max_action = max(0, min(max_action, self.n_actions - 1))
        
        # Final action: minimum of network-optimal and thermal-safe
        action = min(base_action, max_action)
        
        return action
    
    def _compute_network_action(
        self,
        throughput: float,
        buffer_level: float,
        last_action: int,
    ) -> int:
        """Compute network-optimal action (like Pensieve)."""
        chunk_duration = 4.0
        
        best_action = 0
        best_score = -float('inf')
        
        for i in range(self.n_actions):
            bitrate = self.bitrates[i]
            chunk_size_mb = bitrate * chunk_duration / 8
            
            # Download time estimate
            download_time = chunk_size_mb * 8 / max(throughput, 1.0)
            buffer_after = buffer_level - download_time + chunk_duration
            
            # Score components
            quality_score = np.log(bitrate + 1)
            safety_score = 1.0 if buffer_after > 4.0 else buffer_after / 4.0
            smoothness_score = 1.0 - abs(i - last_action) / self.n_actions
            
            # Rebuffer penalty
            if buffer_after < 0:
                rebuffer_penalty = 10.0 * abs(buffer_after)
            else:
                rebuffer_penalty = 0.0
            
            score = quality_score + 0.5 * safety_score + 0.2 * smoothness_score - rebuffer_penalty
            
            if score > best_score:
                best_score = score
                best_action = i
        
        return best_action
    
    def _apply_thermal_modulation(
        self,
        action_probs: 'torch.Tensor',
        observation: np.ndarray,
    ) -> 'torch.Tensor':
        """Apply thermal-aware modulation to action probabilities."""
        # Extract thermal features
        dT_dt = observation[12]
        temp_normalized = observation[14]
        temperature = temp_normalized * 45.0 + 25.0
        
        # Create thermal mask
        mask = torch.ones(self.n_actions)
        
        # Penalize high bitrates when temperature is high or rising
        if temperature > self.T_warning or dT_dt > self.dT_dt_warning:
            # Exponentially decrease probability of high bitrates
            for i in range(self.n_actions):
                if i > self.n_actions // 2:
                    penalty = 0.5 ** (i - self.n_actions // 2)
                    mask[i] = penalty
        
        # Apply mask
        modulated = action_probs * mask
        
        # Renormalize
        modulated = modulated / (modulated.sum() + 1e-8)
        
        return modulated
    
    def reset(self):
        """Reset agent state for new episode."""
        self.hidden_state = None
    
    def get_thermal_status(
        self,
        observation: np.ndarray,
    ) -> Dict[str, Any]:
        """Get current thermal assessment."""
        dT_dt = observation[12]
        temp_normalized = observation[14]
        temperature = temp_normalized * 45.0 + 25.0
        
        if temperature > self.T_critical:
            status = "critical"
        elif temperature > self.T_cautious:
            status = "cautious"
        elif temperature > self.T_warning:
            status = "warning"
        else:
            status = "safe"
        
        if dT_dt > self.dT_dt_critical:
            trend = "rapid_heating"
        elif dT_dt > self.dT_dt_warning:
            trend = "heating"
        elif dT_dt < -0.5:
            trend = "cooling"
        else:
            trend = "stable"
        
        return {
            "temperature": temperature,
            "dT_dt": dT_dt,
            "status": status,
            "trend": trend,
        }


class DeepENetwork(nn.Module):
    """
    Pointwise GRU Network for Deep-E.
    
    Architecture optimized for mobile inference:
    - GRU over LSTM (25% fewer parameters)
    - Small hidden size (128 units)
    - Pointwise operations for ARM NEON compatibility
    """
    
    def __init__(
        self,
        obs_dim: int,
        n_actions: int,
        hidden_size: int = 128,
    ):
        super().__init__()
        
        self.hidden_size = hidden_size
        
        # Input embedding
        self.input_embed = nn.Sequential(
            nn.Linear(obs_dim, hidden_size),
            nn.ReLU(),
        )
        
        # Pointwise GRU
        self.gru = nn.GRU(
            input_size=hidden_size,
            hidden_size=hidden_size,
            num_layers=1,
            batch_first=True,
        )
        
        # Actor head (policy)
        self.actor = nn.Sequential(
            nn.Linear(hidden_size, hidden_size // 2),
            nn.ReLU(),
            nn.Linear(hidden_size // 2, n_actions),
            nn.Softmax(dim=-1),
        )
        
        # Critic head (value function)
        self.critic = nn.Sequential(
            nn.Linear(hidden_size, hidden_size // 2),
            nn.ReLU(),
            nn.Linear(hidden_size // 2, 1),
        )
    
    def forward(
        self,
        obs: 'torch.Tensor',
        hidden: Optional['torch.Tensor'] = None,
    ) -> Tuple['torch.Tensor', 'torch.Tensor']:
        """
        Forward pass.
        
        Args:
            obs: Observation tensor [batch, obs_dim]
            hidden: GRU hidden state [1, batch, hidden_size]
            
        Returns:
            action_probs: Policy distribution [batch, n_actions]
            hidden: Updated hidden state
        """
        batch_size = obs.shape[0]
        
        # Initialize hidden if needed
        if hidden is None:
            hidden = torch.zeros(1, batch_size, self.hidden_size)
        
        # Embed input
        x = self.input_embed(obs)
        x = x.unsqueeze(1)  # Add sequence dimension
        
        # GRU forward
        gru_out, hidden = self.gru(x, hidden)
        gru_out = gru_out.squeeze(1)  # Remove sequence dimension
        
        # Compute action probabilities
        action_probs = self.actor(gru_out)
        
        return action_probs, hidden
    
    def get_value(
        self,
        obs: 'torch.Tensor',
        hidden: Optional['torch.Tensor'] = None,
    ) -> 'torch.Tensor':
        """Get value estimate for observation."""
        if hidden is None:
            hidden = torch.zeros(1, obs.shape[0], self.hidden_size)
        
        x = self.input_embed(obs)
        x = x.unsqueeze(1)
        gru_out, _ = self.gru(x, hidden)
        gru_out = gru_out.squeeze(1)
        
        return self.critic(gru_out)
