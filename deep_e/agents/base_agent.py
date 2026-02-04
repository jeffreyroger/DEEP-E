"""
Base Agent class for ABR algorithms.

Provides common interface for all ABR agents (baseline and Deep-E).
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
import numpy as np


class BaseAgent(ABC):
    """
    Abstract base class for ABR agents.
    
    All agents must implement:
    - select_action: Choose bitrate given observation
    - reset: Reset agent state
    """
    
    def __init__(
        self,
        bitrates: List[float],
        name: str = "BaseAgent",
    ):
        """
        Initialize agent.
        
        Args:
            bitrates: List of available bitrates (Mbps)
            name: Agent identifier
        """
        self.bitrates = bitrates
        self.n_actions = len(bitrates)
        self.name = name
        
    @abstractmethod
    def select_action(
        self,
        observation: np.ndarray,
        info: Optional[Dict[str, Any]] = None,
    ) -> int:
        """
        Select bitrate action given observation.
        
        Args:
            observation: Environment observation vector
            info: Additional info from environment
            
        Returns:
            Action index (bitrate selection)
        """
        pass
    
    def reset(self):
        """Reset agent state for new episode."""
        pass
    
    def get_name(self) -> str:
        """Get agent name."""
        return self.name
