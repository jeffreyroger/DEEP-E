import gymnasium as gym
import numpy as np
from deep_e.agents.thermal_echo_agent import PyThermalModel, PyPowerModel, PyPhoneProfiler

class ThermalEchoWrapper(gym.Wrapper):
    """
    Gym Wrapper that enforces ThermalEcho Personal Logic on actions.
    
    Acts as the 'Video Player Logic' layer:
    1. Intercepts Agent Action
    2. Applies Personalization Floor (PhoneProfiler)
    3. Applies EchoThrottle (Safety Veto)
    4. execute enforced action in Env
    """
    def __init__(self, env, bitrates, device_model="smartphone"):
        super().__init__(env)
        self.bitrates = bitrates
        self.device_model = device_model
        
        # Internal ThermalEcho Components
        self.thermal_model = PyThermalModel()
        self.power_model = PyPowerModel(bitrates)
        
        # We need a profiler instance. 
        # In a real training session, we might want the profiler to 'learn' across episodes 
        # or stays static. For robust training, let's keep it static/default or 
        # reset it occasionally?
        # The prompt implies standard training on 'existing data'.
        # We'll instantiate a fresh profiler.
        self.profiler = PyPhoneProfiler()
        
        # Cache for observation parsing
        self.last_obs = None
        self.last_info = None

    def reset(self, **kwargs):
        obs, info = self.env.reset(**kwargs)
        self.last_obs = obs
        self.last_info = info
        # Profiler update logic (simulated validation session end) could go here
        return obs, info

    def step(self, action):
        # 1. Parse Environment State from Observation/Info
        # We need temperature and thermal stats to run the logic.
        
        # Try to get exact state from info (ground truth from sim)
        # If not available, we can't run the logic accurately.
        if self.last_info is None:
            # First step or error, pass through
            return self.env.step(action)
            
        temp_c = self.last_info.get("temperature", 30.0)
        
        # Construct inputs for EchoLogic
        headroom = 1.0 - (temp_c - 30.0) / 30.0
        headroom = max(0.0, min(1.0, headroom))
        
        normalized_temp = (temp_c - 25.0) / 35.0
        
        # 2. Personalization Floor
        profile = self.profiler.get_profile(self.device_model)
        personal_floor = profile.optimal_bitrate_idx
        
        # 3. EchoThrottle (Safety Veto)
        final_action = self._echo_throttle_decision(
            headroom=headroom,
            normalized_temp=normalized_temp,
            rl_action=action, # The PPO Agent's proposed action
            personal_floor=personal_floor
        )
        
        # Bound by Safe Max
        safe_max = profile.safe_max_bitrate_idx
        final_action = max(personal_floor, min(final_action, safe_max))
        
        # 4. Execute Enforced Action
        obs, reward, terminated, truncated, info = self.env.step(final_action)
        
        self.last_obs = obs
        self.last_info = info
        
        return obs, reward, terminated, truncated, info

    def _echo_throttle_decision(self, headroom, normalized_temp, rl_action, personal_floor):
        # Logic copied from ThermalEchoAgent/_echo_throttle_decision
        # to ensure training environment matches evaluation agent exactly.
        
        if headroom < 0.50: thermal_factor = 0.50
        elif headroom < 0.75: thermal_factor = 0.70
        elif headroom < 0.90: thermal_factor = 0.85
        else: thermal_factor = 1.00
        
        candidate_bitrate = int(max(personal_floor, rl_action) * thermal_factor)
        
        current_T = normalized_temp * 35.0 + 25.0
        
        # Forecast 3 steps (6s)
        projected_T = self.thermal_model.forecast_temperature(
            current_T,
            self.power_model.total_power(candidate_bitrate, current_T, True),
            steps_ahead=3
        )
        
        if projected_T > 57.0:
            return max(personal_floor, candidate_bitrate - 1)
        else:
            return candidate_bitrate
