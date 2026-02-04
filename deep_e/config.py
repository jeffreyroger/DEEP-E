"""
Configuration module for Deep-E framework.

Contains validated thermal parameters from the research paper (Table 2)
and device form factor profiles for Adaptive Thermal Scaling (ATS).
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List


class DeviceType(Enum):
    """Mobile device form factors with distinct thermal characteristics."""
    SMARTPHONE = "smartphone"
    TABLET = "tablet"
    FOLDABLE_FOLDED = "foldable_folded"
    FOLDABLE_OPEN = "foldable_open"


@dataclass
class DeviceProfile:
    """
    Thermal profile for a specific device form factor.
    
    Parameters validated against empirical literature (Section 5.1, Table 2):
    - R_th: Thermal resistance (Junction-to-Ambient) in K/W
    - C_th: Thermal capacitance of SoC package in J/K
    - C_th_battery: Battery thermal capacitance in J/K
    - sigma: ATS scaling factor for power penalty (Section 3.3)
    """
    name: str
    R_th: float  # K/W - Junction-to-Ambient thermal resistance
    C_th: float  # J/K - SoC thermal capacitance
    C_th_battery: float  # J/K - Battery thermal capacitance
    sigma: float  # ATS scaling factor
    
    @property
    def tau(self) -> float:
        """Thermal time constant τ = R_th × C_th (seconds)."""
        return self.R_th * self.C_th


# Validated device profiles from Table 1 (Section 3.3)
DEVICE_PROFILES: Dict[DeviceType, DeviceProfile] = {
    DeviceType.SMARTPHONE: DeviceProfile(
        name="Smartphone",
        R_th=35.0,      # ~35.8 K/W validated (Cortex-A8)
        C_th=10.0,      # ~9.0 J/K validated
        C_th_battery=150.0,  # ~150.2 J/K validated
        sigma=1.0,      # Baseline
    ),
    DeviceType.TABLET: DeviceProfile(
        name="Tablet",
        R_th=17.5,      # 15-20 K/W (larger surface area)
        C_th=30.0,      # Higher thermal mass
        C_th_battery=300.0,  # Larger battery
        sigma=0.6,      # Relaxed penalty
    ),
    DeviceType.FOLDABLE_FOLDED: DeviceProfile(
        name="Foldable (Folded)",
        R_th=42.0,      # >40 K/W (hinge bottleneck, halved surface)
        C_th=15.0,      # Medium capacitance
        C_th_battery=150.0,
        sigma=1.2,      # Aggressive penalty
    ),
    DeviceType.FOLDABLE_OPEN: DeviceProfile(
        name="Foldable (Open)",
        R_th=25.0,      # ~25 K/W (full surface area)
        C_th=15.0,
        C_th_battery=150.0,
        sigma=0.8,      # Moderate penalty
    ),
}


@dataclass
class ThermalConfig:
    """
    Thermal simulation parameters.
    
    All values validated against empirical literature (Section 5, Table 2).
    """
    # Temperature thresholds (°C)
    T_ambient: float = 30.0       # Warm environment (pocket/summer)
    T_skin_limit: float = 45.0    # Ergonomic limit (IEC 60950-1)
    T_heating_wall: float = 60.0  # Exponential leakage onset
    T_shutdown: float = 70.0      # Thermal shutdown threshold
    
    # Simulation parameters
    dt: float = 0.1               # Time step (100ms = 10Hz polling)
    thermal_noise_std: float = 0.1  # Sensor noise (°C)


@dataclass
class PowerConfig:
    """Power consumption model parameters (Section 6.1)."""
    # Decoder power: P_dec = k_dec × bitrate^alpha_dec
    k_dec: float = 0.7            # Decoder power coefficient (realistic 5G decode)
    alpha_dec: float = 1.2        # Superlinear scaling with bitrate
    
    # Radio power (5G modem active state)
    P_radio_active: float = 3.0   # Watts (5G NR high-throughput)
    P_radio_idle: float = 0.1     # Watts
    
    # Leakage power: P_leak = P_leak_base × exp((T - T_wall) / T_scale)
    P_leak_base: float = 0.15     # Base leakage power (W)
    T_leak_scale: float = 10.0    # Temperature scaling factor
    
    # Baseline device power (display, sensors, etc.)
    P_baseline: float = 0.8       # Watts (bright display + sensors)


@dataclass  
class NetworkConfig:
    """Network simulation parameters (Fjord5G-inspired)."""
    # Throughput characteristics (Mbps)
    throughput_mean: float = 50.0
    throughput_std: float = 20.0
    throughput_min: float = 5.0
    throughput_max: float = 150.0
    
    # Temporal correlation (random walk)
    throughput_correlation: float = 0.8
    
    # Chunk parameters
    chunk_duration: float = 4.0   # seconds per chunk
    
    # Available bitrates (Mbps)
    bitrates: List[float] = field(default_factory=lambda: [
        0.3,   # 360p
        0.75,  # 480p
        1.2,   # 720p
        1.85,  # 720p60
        2.85,  # 1080p
        4.3,   # 1080p60
        8.0,   # 1440p
        12.0,  # 4K
    ])


@dataclass
class TrainingConfig:
    """Training hyperparameters."""
    # PPO parameters
    learning_rate: float = 3e-4
    gamma: float = 0.99
    gae_lambda: float = 0.95
    clip_range: float = 0.2
    ent_coef: float = 0.01
    
    # Training schedule
    total_timesteps: int = 500_000
    n_steps: int = 2048
    batch_size: int = 64
    n_epochs: int = 10
    
    # GRU architecture
    gru_hidden_size: int = 128
    history_length: int = 8  # Throughput history window


@dataclass
class RewardConfig:
    """Reward function parameters (Section 4)."""
    # QoE weights
    quality_weight: float = 1.0
    rebuffer_penalty: float = 4.3   # Heavy penalty for stalls
    smoothness_weight: float = 1.0  # Quality switching penalty
    
    # Thermal penalty
    power_weight: float = 0.1       # μ(E_t) base value
    heating_wall_penalty: float = 10.0  # Extra penalty above 60°C


@dataclass
class Config:
    """Master configuration for Deep-E framework."""
    thermal: ThermalConfig = field(default_factory=ThermalConfig)
    power: PowerConfig = field(default_factory=PowerConfig)
    network: NetworkConfig = field(default_factory=NetworkConfig)
    training: TrainingConfig = field(default_factory=TrainingConfig)
    reward: RewardConfig = field(default_factory=RewardConfig)
    
    # Current device profile
    device_type: DeviceType = DeviceType.SMARTPHONE
    
    @property
    def device(self) -> DeviceProfile:
        """Get current device profile."""
        return DEVICE_PROFILES[self.device_type]
    
    # Simulation settings
    max_steps: int = 500          # ~33 minutes at 4s chunks
    video_length: int = 500       # Long video to stress thermal limits
    buffer_max: float = 30.0      # Maximum buffer (seconds)


def get_config(device_type: str = "smartphone") -> Config:
    """Factory function to create config with specified device type."""
    device_map = {
        "smartphone": DeviceType.SMARTPHONE,
        "tablet": DeviceType.TABLET,
        "foldable_folded": DeviceType.FOLDABLE_FOLDED,
        "foldable_open": DeviceType.FOLDABLE_OPEN,
    }
    config = Config()
    config.device_type = device_map.get(device_type.lower(), DeviceType.SMARTPHONE)
    return config
