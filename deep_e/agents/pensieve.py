"""
Simplified Pensieve Implementation.

Pensieve is a neural ABR algorithm that uses throughput prediction
and network features to select bitrate. Like BOLA, it is THERMALLY BLIND
and will cause thermal issues in high-bandwidth scenarios.

This is a simplified implementation that captures Pensieve's behavior
without the full A3C training infrastructure. It uses a simple MLP
to predict optimal bitrate based on network features.

Reference: Mao et al., "Neural Adaptive Video Streaming with Pensieve"
(SIGCOMM 2017)
"""

from typing import Any, Dict, List, Optional
import numpy as np

from deep_e.agents.base_agent import BaseAgent


class PensieveAgent(BaseAgent):
    """
    Simplified Pensieve ABR Agent.
    
    Uses network features (throughput history, buffer level) to select
    bitrate. Learns a policy that maximizes network-layer QoE.
    
    Key limitation: Like BOLA, it has no thermal awareness and will
    aggressively select high bitrates when network permits, causing
    thermal runaway.
    """
    
    def __init__(
        self,
        bitrates: List[float],
        history_length: int = 8,
        buffer_target: float = 15.0,
    ):
        """
        Initialize Pensieve agent.
        
        Args:
            bitrates: Available bitrate options (Mbps)
            history_length: Throughput history window size
            buffer_target: Target buffer level (seconds)
        """
        super().__init__(bitrates=bitrates, name="Pensieve")
        
        self.history_length = history_length
        self.buffer_target = buffer_target
        
        # Simple policy: weighted combination of features
        # In full Pensieve, this would be a trained neural network
        self._init_policy_weights()
        
    def _init_policy_weights(self):
        """Initialize policy weights (simulating trained network)."""
        # These weights approximate a trained Pensieve policy
        # Real Pensieve would learn these through A3C
        
        # Throughput weights: recent samples matter more
        self.throughput_weights = np.array([
            0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2
        ])
        self.throughput_weights /= self.throughput_weights.sum()
        
        # Buffer weight: how much buffer influences quality selection
        self.buffer_weight = 0.5
        
        # Quality inertia: tendency to stay at current quality
        self.inertia_weight = 0.2
        
    def select_action(
        self,
        observation: np.ndarray,
        info: Optional[Dict[str, Any]] = None,
    ) -> int:
        """
        Select bitrate using Pensieve-style policy.
        
        Pensieve considers:
        - Throughput history (for bandwidth prediction)
        - Current buffer level
        - Previous quality (for stability)
        
        Args:
            observation: Environment observation
            info: Additional info
            
        Returns:
            Selected bitrate index
        """
        # Extract features from observation
        throughput_history = observation[:self.history_length]
        buffer_normalized = observation[8]
        last_bitrate_normalized = observation[10]
        
        # Denormalize
        throughput_history_mbps = throughput_history * 25.0 + 50.0
        buffer_level = buffer_normalized * 30.0
        last_action = int(last_bitrate_normalized * (self.n_actions - 1))
        
        # Predict effective throughput (weighted average)
        predicted_throughput = np.dot(
            throughput_history_mbps,
            self.throughput_weights
        )
        predicted_throughput = max(predicted_throughput, 5.0)
        
        # Compute scores for each bitrate
        scores = np.zeros(self.n_actions)
        
        for i in range(self.n_actions):
            bitrate = self.bitrates[i]
            chunk_size_mb = bitrate * 4.0 / 8  # 4s chunks
            
            # Can we download this in time?
            download_time = chunk_size_mb * 8 / predicted_throughput
            buffer_after = buffer_level - download_time + 4.0
            
            # Score components
            quality_score = np.log(bitrate + 1)  # Utility
            safety_score = max(0, buffer_after / self.buffer_target)
            inertia_score = 1.0 - abs(i - last_action) / self.n_actions
            
            # Will this cause rebuffer?
            if buffer_after < 0:
                rebuffer_penalty = -10.0 * abs(buffer_after)
            else:
                rebuffer_penalty = 0.0
            
            # Combined score
            scores[i] = (
                quality_score 
                + self.buffer_weight * safety_score
                + self.inertia_weight * inertia_score
                + rebuffer_penalty
            )
        
        # Select best action
        best_action = int(np.argmax(scores))
        
        # Apply conservative constraint if buffer is low
        if buffer_level < 4.0:
            # Emergency: limit to lower half of bitrates
            best_action = min(best_action, self.n_actions // 2)
        
        return best_action
    
    def reset(self):
        """Reset agent state."""
        pass  # Simplified Pensieve is nearly stateless


class AdaptivePensieveAgent(PensieveAgent):
    """
    Slightly more adaptive Pensieve variant.
    
    This variant adjusts its aggressiveness based on throughput variance,
    making it slightly smarter but still thermally blind.
    """
    
    def __init__(self, bitrates: List[float], **kwargs):
        super().__init__(bitrates, **kwargs)
        self.name = "Pensieve-Adaptive"
        self.throughput_variance_history = []
    
    def select_action(
        self,
        observation: np.ndarray,
        info: Optional[Dict[str, Any]] = None,
    ) -> int:
        """Select bitrate with variance awareness."""
        # Track throughput variance
        throughput_history = observation[:self.history_length]
        variance = np.var(throughput_history)
        self.throughput_variance_history.append(variance)
        
        # If variance is high, be more conservative
        action = super().select_action(observation, info)
        
        if variance > 0.5:  # High variance
            action = max(0, action - 1)
        
        return action
    
    def reset(self):
        """Reset variance tracking."""
        self.throughput_variance_history = []
