"""
BOLA (Buffer Occupancy based Lyapunov Algorithm) Implementation.

BOLA is a widely-used ABR algorithm that optimizes bitrate selection
based on buffer level. It provides provable QoE guarantees but is
THERMALLY BLIND - it has no awareness of device temperature or power.

This implementation demonstrates the "Reality Gap" described in the paper:
BOLA aggressively selects maximum quality when buffer is healthy,
leading to thermal runaway in high-bandwidth 5G scenarios.

Reference: Spiteri et al., "BOLA: Near-Optimal Bitrate Adaptation for 
Online Videos" (INFOCOM 2016)
"""

from typing import Any, Dict, List, Optional
import numpy as np

from deep_e.agents.base_agent import BaseAgent


class BOLAAgent(BaseAgent):
    """
    BOLA ABR Agent.
    
    Uses buffer level to select bitrate with Lyapunov optimization.
    Formula: Select highest bitrate such that download won't cause rebuffer.
    
    Key limitation: No thermal awareness. Will cause thermal runaway
    in high-throughput 5G scenarios.
    """
    
    def __init__(
        self,
        bitrates: List[float],
        buffer_target: float = 15.0,
        buffer_min: float = 4.0,
        gamma: float = 5.0,
    ):
        """
        Initialize BOLA agent.
        
        Args:
            bitrates: Available bitrate options (Mbps)
            buffer_target: Target buffer level (seconds)
            buffer_min: Minimum safe buffer level (seconds)
            gamma: Smoothing parameter for quality jumps
        """
        super().__init__(bitrates=bitrates, name="BOLA")
        
        self.buffer_target = buffer_target
        self.buffer_min = buffer_min
        self.gamma = gamma
        
        # Utility values for each bitrate (log utility)
        self.utilities = np.log(np.array(bitrates) + 1)
        
        # Compute BOLA parameters
        self._compute_bola_params()
        
    def _compute_bola_params(self):
        """Compute BOLA V and γ parameters."""
        # Simplified BOLA parameters
        # V balances utility vs buffer depletion
        # Higher V -> more aggressive (higher bitrates)
        
        # Normalize utilities
        u_min = self.utilities[0]
        u_max = self.utilities[-1]
        
        # V parameter based on buffer target
        self.V = (self.buffer_target - self.buffer_min) / (u_max - u_min + 1e-6)
        
    def select_action(
        self,
        observation: np.ndarray,
        info: Optional[Dict[str, Any]] = None,
    ) -> int:
        """
        Select bitrate using BOLA algorithm.
        
        BOLA selects the bitrate that maximizes:
        (V × utility + buffer_level - chunk_duration) / chunk_size
        
        This leads to higher bitrates when buffer is healthy.
        
        Args:
            observation: Environment observation
            info: Additional info (buffer_level, etc.)
            
        Returns:
            Selected bitrate index
        """
        # Extract buffer level from observation
        # Observation format: [throughput_history(8), buffer, chunks_rem, 
        #                      last_br, tau_dec, dT_dt, soc, temp]
        buffer_normalized = observation[8]  # After 8 throughput values
        buffer_level = buffer_normalized * 30.0  # Denormalize (buffer_max = 30)
        
        # BOLA score for each bitrate
        # score_m = (V × u_m + buffer_level) / S_m
        # where S_m is chunk size at bitrate m
        
        chunk_duration = 4.0  # seconds
        chunk_sizes = np.array(self.bitrates) * chunk_duration / 8  # MB
        
        scores = np.zeros(self.n_actions)
        for i in range(self.n_actions):
            # BOLA objective
            numerator = self.V * self.utilities[i] + buffer_level - chunk_duration
            denominator = chunk_sizes[i] + 1e-6
            scores[i] = numerator / denominator
        
        # Apply buffer constraints
        # If buffer is low, be more conservative
        if buffer_level < self.buffer_min:
            # Emergency: select lowest bitrate
            return 0
        
        # If buffer is very high, allow max quality
        if buffer_level > self.buffer_target * 1.5:
            return self.n_actions - 1
        
        # Select action with highest score that's safe
        # Estimate download time and ensure we won't rebuffer
        
        # Get throughput estimate (mean of recent history)
        throughput_history = observation[:8]
        throughput_mean = (np.mean(throughput_history) * 25.0 + 50.0)  # Denormalize
        throughput_mean = max(throughput_mean, 5.0)  # Floor at 5 Mbps
        
        best_action = 0
        best_score = -float('inf')
        
        for i in range(self.n_actions):
            # Estimate download time
            download_time = chunk_sizes[i] * 8 / throughput_mean
            
            # Check if safe (won't cause rebuffer)
            if download_time < buffer_level + chunk_duration:
                if scores[i] > best_score:
                    best_score = scores[i]
                    best_action = i
        
        return best_action
    
    def reset(self):
        """Reset agent state."""
        pass  # BOLA is stateless


class AggressiveBOLAAgent(BOLAAgent):
    """
    Aggressive BOLA variant for demonstrating thermal issues.
    
    This variant is even more aggressive about selecting high bitrates,
    making thermal runaway more pronounced in simulations.
    """
    
    def __init__(self, bitrates: List[float], **kwargs):
        super().__init__(bitrates, **kwargs)
        self.name = "BOLA-Aggressive"
        # Increase V for more aggressive behavior
        self.V *= 2.0
    
    def select_action(
        self,
        observation: np.ndarray,
        info: Optional[Dict[str, Any]] = None,
    ) -> int:
        """More aggressive bitrate selection."""
        action = super().select_action(observation, info)
        
        # Bump up quality if buffer is healthy
        buffer_normalized = observation[8]
        if buffer_normalized > 0.3:  # >30% buffer
            action = min(action + 1, self.n_actions - 1)
        
        return action
