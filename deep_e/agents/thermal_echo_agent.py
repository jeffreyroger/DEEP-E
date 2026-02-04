import numpy as np
from typing import Dict, Any, List, Optional, Tuple
import math
from dataclasses import dataclass

from deep_e.agents.deep_e_agent import DeepEAgent
from deep_e.agents.base_agent import BaseAgent
from deep_e.config import get_config

# --- Internal Models (Ports from Kotlin) ---

class PyThermalModel:
    """Exact port of ThermalModel.kt"""
    def __init__(self):
        self.Rth = 0.12  # K/W
        self.Cth = 450.0 # J/K
        self.tau = self.Rth * self.Cth
        self.T_ambient = 25.0 # °C
        
    def forecast_temperature(self, current_T: float, P_total: float, steps_ahead: int = 3, dt: float = 2.0) -> float:
        T = current_T
        for _ in range(steps_ahead):
            # T = T + ((P_total * Rth - (T - T_ambient)) * dt) / tau
            T = T + ((P_total * self.Rth - (T - self.T_ambient)) * dt) / self.tau
        return T

class PyPowerModel:
    """Exact port of PowerModel.kt"""
    def __init__(self, bitrates: List[float]):
        self.k_dec = 0.0012
        self.alpha = 1.3
        self.P_baseline = 1.2
        self.P_radio_active = 3.0
        self.P_base_leak = 0.8
        self.T_wall = 60.0
        self.T_scale = 8.0
        self.bitrates = bitrates

    def total_power(self, bitrate_idx: int, current_T: float, is_downloading: bool) -> float:
        bitrate_mbps = self.bitrates[bitrate_idx]
        P_dec = self.k_dec * math.pow(bitrate_mbps, self.alpha)
        P_radio = self.P_radio_active if is_downloading else 0.5
        P_leak = self.P_base_leak * math.exp((current_T - self.T_wall) / self.T_scale)
        return self.P_baseline + P_dec + P_radio + P_leak

@dataclass
class DeviceProfile:
    optimal_bitrate_idx: int = 3
    safe_max_bitrate_idx: int = 5
    thermal_efficiency: float = 0.5
    battery_drain_per_mbps: float = 0.1
    safe_max_temp: float = 55.0
    sessions: int = 0

class PyPhoneProfiler:
    """Mock of PhoneProfiler.kt"""
    def __init__(self):
        self.profiles: Dict[str, DeviceProfile] = {}
        # Pre-seed a profile for "smartphone"
        self.profiles["smartphone"] = DeviceProfile()
        
    def get_profile(self, model: str) -> DeviceProfile:
        if model not in self.profiles:
            self.profiles[model] = DeviceProfile()
        return self.profiles[model]
        
    def update_profile(self, model: str, session_data: Dict[str, Any]):
        p = self.get_profile(model)
        
        # Logic from Kotlin
        drain_rate = session_data["battery_delta"] / session_data["duration_min"]
        
        # NOTE: Logic assumes positive drain_rate is bad (>1.2)
        # So inputs must be magnitude.
        
        if drain_rate > 1.2:
            p.optimal_bitrate_idx = max(1, p.optimal_bitrate_idx - 1)
            p.thermal_efficiency *= 0.9
        elif drain_rate < 0.4 and session_data["max_temp"] < 52.0:
            p.optimal_bitrate_idx = min(6, p.optimal_bitrate_idx + 1)
            p.thermal_efficiency *= 1.05
            
        if session_data["max_temp"] > 62.0:
            p.safe_max_bitrate_idx = max(2, p.safe_max_bitrate_idx - 1)
            
        p.sessions += 1

class ThermalEchoAgent(BaseAgent):
    """
    ThermalEcho Personal Agent (Python Port).
    
    Wraps Deep-E agent and applies:
    1. Personalization Floor (PhoneProfiler)
    2. EchoThrottle (Safety Veto)
    """
    def __init__(self, bitrates: List[float], device_model: str = "smartphone", **kwargs):
        super().__init__(bitrates, name="ThermalEcho")
        self.deep_e = DeepEAgent(bitrates, **kwargs)
        
        # Components
        self.thermal_model = PyThermalModel()
        self.power_model = PyPowerModel(bitrates)
        self.profiler = PyPhoneProfiler()
        self.device_model = device_model
        
        # Session State
        self.current_session = {
            "bitrate_sum": 0,
            "count": 0,
            "max_temp": 0.0,
            "start_time": 0, # simulated
            "battery_delta": 0.0 # simulated
        }
        
    def reset(self):
        self.deep_e.reset()
        # End previous session logic (simulating learning step)
        if self.current_session["count"] > 0:
            # Fake session data for sim
            # In sim we don't have real battery drain or duration easily unless passed
            # For this port, we assume 1 iteration = 1 session for simplicity OR just maintain stable profile
            pass
            
        self.current_session = {
            "bitrate_sum": 0,
            "count": 0,
            "max_temp": 0.0,
            "start_time": 0,
            "battery_delta": 0.0
        }

    def select_action(self, observation: np.ndarray, info: Optional[Dict[str, Any]] = None) -> int:
        # 1. Parse State
        # Deep-E obs: [throughput_history(8), buffer, chunks_rem, last_br, tau_dec, dT_dt, soc_bat, temperature]
        # We need: normalizedTemp, thermalHeadroom
        
        # Extract from info if available, else infer from obs
        temp_c = 30.0 # Default
        if info and "temperature" in info:
            temp_c = info["temperature"]
            
        # Simulating thermal headroom from temperature
        # 60C = 0.0 headroom, 30C = 1.0 headroom?
        # A simple linear map for sim:
        # Headroom = 1.0 - (T - 30) / (60 - 30) clipped
        headroom = 1.0 - (temp_c - 30.0) / 30.0
        headroom = max(0.0, min(1.0, headroom))
        
        normalized_temp = (temp_c - 25.0) / 35.0
        
        # 2. Personalization Floor
        profile = self.profiler.get_profile(self.device_model)
        personal_floor = profile.optimal_bitrate_idx # Default 3
        
        # 3. RL Action
        rl_action = self.deep_e.select_action(observation, info)
        
        # 4. EchoThrottle
        # Need "state" object with headroom and normalized_temp
        # We pass these explicitly to helper
        final_action = self._echo_throttle_decision(
            headroom=headroom,
            normalized_temp=normalized_temp,
            rl_action=rl_action,
            personal_floor=personal_floor
        )
        
        # 5. Log (Session update)
        self.current_session["bitrate_sum"] += final_action
        self.current_session["count"] += 1
        self.current_session["max_temp"] = max(self.current_session["max_temp"], temp_c)
        
        safe_max = profile.safe_max_bitrate_idx # Default 5 (wait, prompt said 5 or 6? Code said 5 in default, 6 in logic?)
        # Kotlin "safe_max_bitrate_idx: Int = 5" in data class default.
        # Kotlin logic: "return finalAction.coerceIn(personalFloor, profile?.safe_max_bitrate_idx ?: 6)"
        # I will use the profile value.
        
        return max(personal_floor, min(final_action, safe_max))

    def _echo_throttle_decision(self, headroom: float, normalized_temp: float, rl_action: int, personal_floor: int) -> int:
        """Port of echoThrottleDecision"""
        # Safety Factor
        if headroom < 0.50: thermal_factor = 0.50
        elif headroom < 0.75: thermal_factor = 0.70
        elif headroom < 0.90: thermal_factor = 0.85
        else: thermal_factor = 1.00
        
        candidate_bitrate = int(max(personal_floor, rl_action) * thermal_factor)
        
        # Forecast
        current_T = normalized_temp * 35.0 + 25.0
        
        # Predict 3 steps ahead (6s)
        # Power calc: assume downloading=True for worst case? 
        # Kotlin: "powerModel.totalPower(candidateBitrate, ..., true)"
        projected_T = self.thermal_model.forecast_temperature(
            current_T,
            self.power_model.total_power(candidate_bitrate, current_T, True),
            steps_ahead=3
        )
        
        if projected_T > 57.0:
            return max(personal_floor, candidate_bitrate - 1)
        else:
            return candidate_bitrate
