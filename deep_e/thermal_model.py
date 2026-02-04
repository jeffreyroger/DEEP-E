"""
Thermal Model for Deep-E Framework.

Implements the RC (Resistance-Capacitance) thermal model from Section 3.
The model simulates heat transfer dynamics in mobile devices using the
electrical analogy where:
- Heat flow ≈ Current
- Temperature difference ≈ Voltage  
- Thermal resistance (R_th) ≈ Electrical resistance
- Thermal capacitance (C_th) ≈ Electrical capacitance

Key equation: τ = R_th × C_th (Thermal time constant)
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional, Tuple

from deep_e.config import DeviceProfile, ThermalConfig, DEVICE_PROFILES, DeviceType


@dataclass
class ThermalState:
    """Current thermal state of the device."""
    T_soc: float          # SoC junction temperature (°C)
    T_battery: float      # Battery temperature (°C)
    T_skin: float         # External skin temperature (°C)
    dT_dt: float          # Thermal derivative (°C/s)
    
    @property
    def is_critical(self) -> bool:
        """Check if temperature is in critical zone (above Heating Wall)."""
        return self.T_soc >= 60.0
    
    @property
    def is_shutdown(self) -> bool:
        """Check if thermal shutdown threshold exceeded."""
        return self.T_soc >= 70.0


class ThermalModel:
    """
    RC-based thermal simulation model.
    
    Simulates the thermal dynamics of a mobile device based on the
    electrical analogy. The model uses validated parameters from
    empirical literature (Section 5.1, Table 2).
    
    The key insight is that heat transfer in mobile devices follows
    first-order dynamics characterized by the thermal time constant:
    τ = R_th × C_th
    
    For smartphones: τ ≈ 35 K/W × 10 J/K = 350 seconds
    """
    
    def __init__(
        self,
        device_profile: Optional[DeviceProfile] = None,
        thermal_config: Optional[ThermalConfig] = None,
    ):
        """
        Initialize thermal model.
        
        Args:
            device_profile: Device thermal characteristics (default: smartphone)
            thermal_config: Simulation parameters
        """
        self.device = device_profile or DEVICE_PROFILES[DeviceType.SMARTPHONE]
        self.config = thermal_config or ThermalConfig()
        
        # Initialize state
        self.reset()
        
        # History for derivative calculation
        self._temp_history: list[float] = []
        self._history_length = 5  # Samples for derivative smoothing
        
    def reset(self, T_initial: Optional[float] = None) -> ThermalState:
        """
        Reset thermal state to initial conditions.
        
        Args:
            T_initial: Initial temperature (default: ambient + small offset)
            
        Returns:
            Initial thermal state
        """
        T_start = T_initial or (self.config.T_ambient + 5.0)  # Slightly above ambient
        
        self.T_soc = T_start
        self.T_battery = T_start - 2.0  # Battery slightly cooler
        self.T_skin = T_start - 5.0     # Skin even cooler
        
        self._prev_T_soc = self.T_soc
        self._temp_history = [self.T_soc]
        
        return self.get_state()
    
    def step(self, P_total: float) -> ThermalState:
        """
        Advance thermal simulation by one time step.
        
        Implements the thermal RC dynamics:
        T(t+1) = T(t) + (P_total × R_th - ΔT) × dt / τ
        
        Where:
        - P_total: Total power dissipation (W)
        - R_th: Thermal resistance (K/W)
        - ΔT: Temperature above ambient
        - τ: Thermal time constant
        - dt: Time step
        
        Args:
            P_total: Total power being dissipated (W)
            
        Returns:
            Updated thermal state
        """
        dt = self.config.dt
        R_th = self.device.R_th
        C_th = self.device.C_th
        tau = self.device.tau
        
        # Store previous temperature for derivative
        self._prev_T_soc = self.T_soc
        
        # Temperature rise from power dissipation
        # ΔT_steady_state = P × R_th (final temperature above ambient)
        T_steady = self.config.T_ambient + P_total * R_th
        
        # First-order thermal dynamics toward steady state
        # dT/dt = (T_steady - T_current) / τ
        dT = (T_steady - self.T_soc) * dt / tau
        
        # Add thermal noise (sensor uncertainty)
        noise = np.random.normal(0, self.config.thermal_noise_std)
        
        # Update SoC temperature
        self.T_soc += dT + noise
        
        # Clamp to physical limits
        self.T_soc = max(self.config.T_ambient, self.T_soc)
        
        # Update battery temperature (slower dynamics due to higher C_th)
        tau_battery = R_th * self.device.C_th_battery
        T_battery_steady = self.T_soc - 5.0  # Battery runs cooler
        dT_battery = (T_battery_steady - self.T_battery) * dt / tau_battery
        self.T_battery += dT_battery
        
        # Update skin temperature (even slower, represents chassis)
        # Skin temperature is what the user feels
        T_skin_steady = self.T_soc - 10.0  # Skin much cooler than junction
        self.T_skin += (T_skin_steady - self.T_skin) * dt / (tau * 2)
        
        # Update history for derivative calculation
        self._temp_history.append(self.T_soc)
        if len(self._temp_history) > self._history_length:
            self._temp_history.pop(0)
        
        return self.get_state()
    
    def get_state(self) -> ThermalState:
        """Get current thermal state including derivative."""
        return ThermalState(
            T_soc=self.T_soc,
            T_battery=self.T_battery,
            T_skin=self.T_skin,
            dT_dt=self._compute_derivative(),
        )
    
    def _compute_derivative(self) -> float:
        """
        Compute smoothed thermal derivative (dT/dt).
        
        Uses a simple moving average over recent samples to reduce
        noise while maintaining responsiveness. At 10Hz sampling,
        this provides Nyquist bandwidth for 200ms+ thermal transients
        (Section 2.4).
        
        Returns:
            Temperature rate of change in °C/s
        """
        if len(self._temp_history) < 2:
            return 0.0
        
        # Linear regression for smoothed derivative
        n = len(self._temp_history)
        times = np.arange(n) * self.config.dt
        temps = np.array(self._temp_history)
        
        # Simple finite difference with smoothing
        if n >= 3:
            # Use central difference for middle points
            dT_dt = (temps[-1] - temps[0]) / (times[-1] - times[0])
        else:
            dT_dt = (temps[-1] - temps[-2]) / self.config.dt
        
        return float(dT_dt)
    
    def get_thermal_margin(self) -> float:
        """
        Calculate margin before hitting Heating Wall.
        
        Returns:
            Temperature margin in °C (negative if above wall)
        """
        return self.config.T_heating_wall - self.T_soc
    
    def predict_time_to_threshold(
        self,
        threshold: float,
        P_current: float,
    ) -> float:
        """
        Predict time until temperature reaches threshold.
        
        Uses current thermal dynamics to estimate when the device
        will reach a critical temperature if current power is maintained.
        
        Args:
            threshold: Target temperature (°C)
            P_current: Current power dissipation (W)
            
        Returns:
            Estimated time in seconds (inf if never reached)
        """
        if self.T_soc >= threshold:
            return 0.0
        
        # Steady state temperature at current power
        T_steady = self.config.T_ambient + P_current * self.device.R_th
        
        if T_steady < threshold:
            return float('inf')  # Will never reach threshold
        
        # Time constant approach: T(t) = T_ss - (T_ss - T_0) × exp(-t/τ)
        # Solve for t when T(t) = threshold
        tau = self.device.tau
        T_0 = self.T_soc
        
        # threshold = T_ss - (T_ss - T_0) × exp(-t/τ)
        # exp(-t/τ) = (T_ss - threshold) / (T_ss - T_0)
        # t = -τ × ln((T_ss - threshold) / (T_ss - T_0))
        
        ratio = (T_steady - threshold) / (T_steady - T_0)
        if ratio <= 0:
            return float('inf')
        
        return -tau * np.log(ratio)
    
    def get_thermal_class(self) -> str:
        """
        Classify current thermal state.
        
        Returns:
            One of: "safe", "warning", "critical", "shutdown"
        """
        if self.T_soc >= self.config.T_shutdown:
            return "shutdown"
        elif self.T_soc >= self.config.T_heating_wall:
            return "critical"
        elif self.T_soc >= self.config.T_skin_limit:
            return "warning"
        else:
            return "safe"


def create_thermal_model(
    device_type: str = "smartphone",
    **kwargs,
) -> ThermalModel:
    """
    Factory function to create thermal model for specified device.
    
    Args:
        device_type: One of "smartphone", "tablet", "foldable_folded", "foldable_open"
        **kwargs: Additional thermal config overrides
        
    Returns:
        Configured ThermalModel instance
    """
    device_map = {
        "smartphone": DeviceType.SMARTPHONE,
        "tablet": DeviceType.TABLET,
        "foldable_folded": DeviceType.FOLDABLE_FOLDED,
        "foldable_open": DeviceType.FOLDABLE_OPEN,
    }
    
    device = DEVICE_PROFILES[device_map.get(device_type.lower(), DeviceType.SMARTPHONE)]
    config = ThermalConfig(**kwargs) if kwargs else ThermalConfig()
    
    return ThermalModel(device_profile=device, thermal_config=config)
