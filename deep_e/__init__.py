"""
Deep-E: Hardware-Aware ABR Streaming Framework

A reinforcement learning framework for thermal-aware Adaptive Bitrate streaming.
"""

from deep_e.config import Config, DeviceProfile
from deep_e.thermal_model import ThermalModel
from deep_e.power_model import PowerModel
from deep_e.network_simulator import NetworkSimulator

__version__ = "0.1.0"
__all__ = [
    "Config",
    "DeviceProfile", 
    "ThermalModel",
    "PowerModel",
    "NetworkSimulator",
]
