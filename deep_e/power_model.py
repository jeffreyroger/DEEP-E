"""
Power Consumption Model for Deep-E Framework.

Models the three main power consumption components in mobile video streaming:
1. P_dec: Decoder power (scales superlinearly with bitrate)
2. P_radio: Radio/modem power (5G active vs idle state)
3. P_leak: Leakage power (exponential above Heating Wall)

Key insight from paper (Section 5.2):
Leakage current scales exponentially with temperature:
I_sub ∝ exp((V_gs - V_th) / (n × V_T))
where V_T = kT/q increases with temperature.

Above 60°C (Heating Wall), leakage adds 1-2W of "parasitic" heat,
causing thermal runaway if not controlled.
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional

from deep_e.config import PowerConfig, ThermalConfig


@dataclass
class PowerBreakdown:
    """Detailed breakdown of power consumption."""
    P_dec: float       # Decoder power (W)
    P_radio: float     # Radio/modem power (W)
    P_leak: float      # Leakage power (W)
    P_baseline: float  # Baseline device power (W)
    P_total: float     # Total power (W)
    
    @property
    def is_efficient(self) -> bool:
        """Check if operating in efficient regime (low leakage)."""
        return self.P_leak < 0.2
    
    def to_dict(self) -> dict:
        """Convert to dictionary for logging."""
        return {
            "P_dec": self.P_dec,
            "P_radio": self.P_radio,
            "P_leak": self.P_leak,
            "P_baseline": self.P_baseline,
            "P_total": self.P_total,
        }


class PowerModel:
    """
    Power consumption model for mobile video streaming.
    
    Models the relationship between streaming parameters (bitrate, codec)
    and device power consumption, including the critical temperature-dependent
    leakage power that causes thermal runaway.
    
    From Section 6.1:
    - P_dec ∝ bitrate^1.2 (superlinear decoder complexity)
    - P_radio ≈ 2-3W in active 5G state
    - P_leak grows exponentially above 60°C
    """
    
    # Codec complexity factors (relative to H.264 baseline)
    CODEC_FACTORS = {
        "h264": 1.0,      # Baseline
        "h265": 1.3,      # HEVC - more complex
        "hevc": 1.3,      # Alias for H.265
        "av1": 1.5,       # Most complex
        "vp9": 1.2,       # Between H.264 and HEVC
    }
    
    def __init__(
        self,
        power_config: Optional[PowerConfig] = None,
        thermal_config: Optional[ThermalConfig] = None,
    ):
        """
        Initialize power model.
        
        Args:
            power_config: Power consumption parameters
            thermal_config: Thermal thresholds for leakage calculation
        """
        self.config = power_config or PowerConfig()
        self.thermal = thermal_config or ThermalConfig()
        
    def compute_decoder_power(
        self,
        bitrate: float,
        codec: str = "h264",
    ) -> float:
        """
        Compute decoder power consumption.
        
        From Section 6.1: P_dec ∝ bitrate^1.2
        Higher bitrates require more decode operations per second,
        and the relationship is superlinear due to increased cache
        pressure and memory bandwidth requirements.
        
        Args:
            bitrate: Video bitrate in Mbps
            codec: Codec type ("h264", "h265"/"hevc", "av1", "vp9")
            
        Returns:
            Decoder power in Watts
        """
        codec_factor = self.CODEC_FACTORS.get(codec.lower(), 1.0)
        
        # P_dec = k × bitrate^α × codec_factor
        P_dec = (
            self.config.k_dec 
            * (bitrate ** self.config.alpha_dec) 
            * codec_factor
        )
        
        return P_dec
    
    def compute_radio_power(
        self,
        is_downloading: bool,
        throughput: float = 0.0,
    ) -> float:
        """
        Compute radio/modem power consumption.
        
        5G modems consume significant power (2-3W) in active state.
        Power scales somewhat with throughput but main difference is
        active vs idle state.
        
        Args:
            is_downloading: Whether actively downloading data
            throughput: Current throughput in Mbps (affects active power)
            
        Returns:
            Radio power in Watts
        """
        if not is_downloading:
            return self.config.P_radio_idle
        
        # Active power with slight throughput dependence
        # Higher throughput = more RF activity
        throughput_factor = 1.0 + 0.1 * min(throughput / 100.0, 1.0)
        
        return self.config.P_radio_active * throughput_factor
    
    def compute_leakage_power(self, temperature: float) -> float:
        """
        Compute temperature-dependent leakage power.
        
        From Section 5.2: Leakage current scales exponentially with
        temperature due to the thermal voltage V_T = kT/q in the
        subthreshold current equation.
        
        Below 60°C (Heating Wall): Leakage is negligible
        Above 60°C: Leakage surges, adding 1-2W of parasitic heat
        
        This creates a positive feedback loop (thermal runaway):
        High T → High leakage → More heat → Higher T
        
        Args:
            temperature: SoC junction temperature (°C)
            
        Returns:
            Leakage power in Watts
        """
        T_wall = self.thermal.T_heating_wall
        T_scale = self.config.T_leak_scale
        
        if temperature <= T_wall:
            # Below Heating Wall: minimal leakage
            return self.config.P_leak_base * 0.1
        
        # Exponential growth above Heating Wall
        # P_leak = P_base × exp((T - T_wall) / T_scale)
        delta_T = temperature - T_wall
        P_leak = self.config.P_leak_base * np.exp(delta_T / T_scale)
        
        # Cap at reasonable maximum (physics-based saturation)
        return min(P_leak, 3.0)
    
    def compute_total_power(
        self,
        bitrate: float,
        temperature: float,
        codec: str = "h264",
        is_downloading: bool = True,
        throughput: float = 0.0,
    ) -> PowerBreakdown:
        """
        Compute total device power consumption.
        
        Aggregates all power components:
        P_total = P_dec + P_radio + P_leak + P_baseline
        
        Args:
            bitrate: Video bitrate in Mbps
            temperature: Current SoC temperature (°C)
            codec: Video codec type
            is_downloading: Whether actively downloading
            throughput: Current network throughput (Mbps)
            
        Returns:
            PowerBreakdown with all components
        """
        P_dec = self.compute_decoder_power(bitrate, codec)
        P_radio = self.compute_radio_power(is_downloading, throughput)
        P_leak = self.compute_leakage_power(temperature)
        P_baseline = self.config.P_baseline
        
        P_total = P_dec + P_radio + P_leak + P_baseline
        
        return PowerBreakdown(
            P_dec=P_dec,
            P_radio=P_radio,
            P_leak=P_leak,
            P_baseline=P_baseline,
            P_total=P_total,
        )
    
    def estimate_thermal_impact(
        self,
        bitrate: float,
        current_temp: float,
        R_th: float = 35.0,
    ) -> float:
        """
        Estimate steady-state temperature for given bitrate.
        
        Useful for action selection: predict where temperature
        will stabilize if current bitrate is maintained.
        
        Args:
            bitrate: Video bitrate in Mbps
            current_temp: Current temperature (°C)
            R_th: Thermal resistance (K/W)
            
        Returns:
            Estimated steady-state temperature (°C)
        """
        # Get power at current temperature (approximate)
        power = self.compute_total_power(
            bitrate=bitrate,
            temperature=current_temp,
            is_downloading=True,
        )
        
        # Steady state: T_ss = T_ambient + P × R_th
        T_ambient = self.thermal.T_ambient
        T_steady = T_ambient + power.P_total * R_th
        
        return T_steady
    
    def get_sustainable_bitrate(
        self,
        current_temp: float,
        target_temp: float = 55.0,
        R_th: float = 35.0,
    ) -> float:
        """
        Estimate maximum sustainable bitrate for target temperature.
        
        Useful for thermal-aware bitrate selection: what's the highest
        bitrate that keeps temperature below target?
        
        Args:
            current_temp: Current temperature (°C)
            target_temp: Target maximum temperature (°C)
            R_th: Thermal resistance (K/W)
            
        Returns:
            Estimated sustainable bitrate in Mbps
        """
        T_ambient = self.thermal.T_ambient
        
        # Target power from thermal constraint
        # target_temp = T_ambient + P × R_th
        # P = (target_temp - T_ambient) / R_th
        P_target = (target_temp - T_ambient) / R_th
        
        # Subtract fixed costs
        P_radio = self.config.P_radio_active
        P_leak = self.compute_leakage_power(current_temp)
        P_baseline = self.config.P_baseline
        
        P_decoder_budget = P_target - P_radio - P_leak - P_baseline
        
        if P_decoder_budget <= 0:
            return 0.3  # Minimum bitrate
        
        # Invert decoder power equation
        # P_dec = k × bitrate^α
        # bitrate = (P_dec / k)^(1/α)
        bitrate = (P_decoder_budget / self.config.k_dec) ** (1.0 / self.config.alpha_dec)
        
        return max(0.3, bitrate)


def create_power_model(**kwargs) -> PowerModel:
    """Factory function to create power model with custom parameters."""
    power_config = PowerConfig(**{k: v for k, v in kwargs.items() if hasattr(PowerConfig, k)})
    thermal_config = ThermalConfig(**{k: v for k, v in kwargs.items() if hasattr(ThermalConfig, k)})
    return PowerModel(power_config=power_config, thermal_config=thermal_config)
