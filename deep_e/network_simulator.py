"""
Network Simulator for Deep-E Framework.

Simulates volatile 5G network conditions inspired by the Fjord5G dataset,
which captures maritime 5G networks with high throughput variability.

Key characteristics:
- High peak throughput (up to 150+ Mbps)
- Significant variability (std ~20 Mbps)
- Temporal correlation (network conditions persist)
- Occasional drops and spikes
"""

import numpy as np
from dataclasses import dataclass
from typing import List, Optional, Tuple

from deep_e.config import NetworkConfig


@dataclass
class NetworkState:
    """Current network state."""
    throughput: float      # Current throughput (Mbps)
    latency: float         # RTT latency (ms)
    is_connected: bool     # Connection status
    
    def can_download(self, chunk_size_mb: float, deadline: float) -> bool:
        """Check if chunk can be downloaded within deadline."""
        if not self.is_connected or self.throughput <= 0:
            return False
        download_time = chunk_size_mb * 8 / self.throughput  # seconds
        return download_time <= deadline


class NetworkSimulator:
    """
    Simulates 5G network conditions for ABR streaming.
    
    Uses a correlated random walk to model throughput variations,
    capturing the bursty nature of mobile networks while maintaining
    realistic temporal correlation.
    """
    
    def __init__(
        self,
        config: Optional[NetworkConfig] = None,
        seed: Optional[int] = None,
    ):
        """
        Initialize network simulator.
        
        Args:
            config: Network simulation parameters
            seed: Random seed for reproducibility
        """
        self.config = config or NetworkConfig()
        self.rng = np.random.default_rng(seed)
        
        # State
        self.reset()
        
    def reset(self) -> NetworkState:
        """Reset network to initial state."""
        self._throughput = self.config.throughput_mean
        self._latency = 20.0  # Base latency (ms)
        self._is_connected = True
        self._step = 0
        
        return self.get_state()
    
    def step(self) -> NetworkState:
        """
        Advance network simulation by one time step.
        
        Uses correlated random walk:
        throughput(t+1) = ρ × throughput(t) + (1-ρ) × μ + noise
        
        Returns:
            Updated network state
        """
        self._step += 1
        
        # Correlated random walk
        rho = self.config.throughput_correlation
        mu = self.config.throughput_mean
        sigma = self.config.throughput_std
        
        # Mean reversion with noise
        noise = self.rng.normal(0, sigma * (1 - rho))
        self._throughput = rho * self._throughput + (1 - rho) * mu + noise
        
        # Clamp to valid range
        self._throughput = np.clip(
            self._throughput,
            self.config.throughput_min,
            self.config.throughput_max,
        )
        
        # Occasional network events
        self._apply_network_events()
        
        # Update latency (inversely correlated with throughput somewhat)
        base_latency = 20.0
        latency_noise = self.rng.normal(0, 5.0)
        throughput_factor = 1.0 + 0.5 * (1 - self._throughput / self.config.throughput_max)
        self._latency = max(5.0, base_latency * throughput_factor + latency_noise)
        
        return self.get_state()
    
    def _apply_network_events(self):
        """Apply random network events (drops, spikes, etc.)."""
        # Random disconnection (rare)
        if self.rng.random() < 0.01:
            self._is_connected = False
            self._throughput = 0.0
        elif not self._is_connected and self.rng.random() < 0.3:
            # Reconnection
            self._is_connected = True
            self._throughput = self.config.throughput_mean * 0.5
        
        # Throughput spike (occasional high bandwidth)
        if self._is_connected and self.rng.random() < 0.05:
            self._throughput = min(
                self._throughput * 1.5,
                self.config.throughput_max,
            )
        
        # Throughput drop (interference, handover)
        if self._is_connected and self.rng.random() < 0.05:
            self._throughput = max(
                self._throughput * 0.5,
                self.config.throughput_min,
            )
    
    def get_state(self) -> NetworkState:
        """Get current network state."""
        return NetworkState(
            throughput=self._throughput,
            latency=self._latency,
            is_connected=self._is_connected,
        )
    
    def estimate_download_time(
        self,
        chunk_size_mb: float,
        use_current_throughput: bool = True,
    ) -> float:
        """
        Estimate download time for a chunk.
        
        Args:
            chunk_size_mb: Chunk size in megabytes
            use_current_throughput: Use current or average throughput
            
        Returns:
            Estimated download time in seconds
        """
        if not self._is_connected:
            return float('inf')
        
        throughput = self._throughput if use_current_throughput else self.config.throughput_mean
        
        if throughput <= 0:
            return float('inf')
        
        # Size in Mb (megabits) / throughput in Mbps = time in seconds
        chunk_size_mb_bits = chunk_size_mb * 8
        download_time = chunk_size_mb_bits / throughput
        
        # Add latency
        download_time += self._latency / 1000.0
        
        return download_time
    
    def get_chunk_sizes(
        self,
        chunk_duration: float = 4.0,
        bitrates: Optional[List[float]] = None,
    ) -> List[float]:
        """
        Get chunk sizes in MB for each bitrate option.
        
        Args:
            chunk_duration: Duration of each chunk in seconds
            bitrates: List of bitrates in Mbps (default: use config)
            
        Returns:
            List of chunk sizes in MB
        """
        if bitrates is None:
            bitrates = self.config.bitrates
        
        # Size (MB) = bitrate (Mbps) × duration (s) / 8
        return [br * chunk_duration / 8 for br in bitrates]
    
    def get_throughput_history(
        self,
        n_steps: int = 8,
    ) -> List[float]:
        """
        Get recent throughput history.
        
        Simulates what an ABR agent would observe by generating
        a synthetic history based on current state.
        
        Args:
            n_steps: Number of historical samples
            
        Returns:
            List of throughput values (oldest to newest)
        """
        history = []
        current = self._throughput
        
        # Generate backward-looking history
        for i in range(n_steps):
            # Add noise for historical variation
            noise = self.rng.normal(0, self.config.throughput_std * 0.3)
            historical = current + noise * (n_steps - i) / n_steps
            historical = np.clip(
                historical,
                self.config.throughput_min,
                self.config.throughput_max,
            )
            history.append(historical)
        
        return history


class TraceNetworkSimulator(NetworkSimulator):
    """
    Network simulator that replays from a throughput trace.
    
    Useful for reproducible experiments with real-world traces.
    """
    
    def __init__(
        self,
        trace: List[float],
        config: Optional[NetworkConfig] = None,
    ):
        """
        Initialize with throughput trace.
        
        Args:
            trace: List of throughput values (Mbps)
            config: Network configuration
        """
        super().__init__(config=config)
        self.trace = trace
        self._trace_idx = 0
    
    def reset(self) -> NetworkState:
        """Reset to beginning of trace."""
        self._trace_idx = 0
        self._throughput = self.trace[0] if self.trace else self.config.throughput_mean
        self._latency = 20.0
        self._is_connected = True
        return self.get_state()
    
    def step(self) -> NetworkState:
        """Advance to next trace value."""
        self._trace_idx = (self._trace_idx + 1) % len(self.trace)
        self._throughput = self.trace[self._trace_idx]
        
        # Latency varies with throughput
        base_latency = 20.0
        throughput_factor = 1.0 + 0.3 * (1 - self._throughput / self.config.throughput_max)
        self._latency = base_latency * throughput_factor
        
        return self.get_state()


def generate_fjord5g_trace(
    duration_steps: int = 500,
    seed: Optional[int] = None,
) -> List[float]:
    """
    Generate a synthetic Fjord5G-like trace.
    
    Captures characteristics of maritime 5G networks:
    - High variability
    - Occasional dead zones
    - Bursty high-throughput periods
    
    Args:
        duration_steps: Number of time steps
        seed: Random seed
        
    Returns:
        List of throughput values (Mbps)
    """
    rng = np.random.default_rng(seed)
    
    trace = []
    throughput = 50.0  # Start at mean
    
    for _ in range(duration_steps):
        # Correlated random walk with occasional events
        throughput += rng.normal(0, 10.0)
        
        # Dead zone (maritime shadowing)
        if rng.random() < 0.02:
            throughput = 5.0
        
        # 5G burst
        if rng.random() < 0.05:
            throughput = rng.uniform(100, 150)
        
        # Clamp and store
        throughput = np.clip(throughput, 5.0, 150.0)
        trace.append(throughput)
    
    return trace
