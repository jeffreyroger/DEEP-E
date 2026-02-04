"""
Fjord5G Network Traces for Deep-E Framework.

Realistic 5G network traces based on the Fjord5G dataset characteristics,
which captures maritime 5G connectivity with high variability typical of
coastal and near-shore regions.

Fjord5G characteristics (from IEEE VTC2025-Spring paper):
- High peak throughput (100+ Mbps)
- Significant variability due to maritime conditions
- Occasional handovers and coverage gaps
- Bursty high-bandwidth periods
"""

import numpy as np
from pathlib import Path
from typing import List, Optional, Tuple
import json


# Fjord5G-inspired statistical parameters
# Based on maritime 5G measurements from Kiel Fjord, Germany
FJORD5G_PARAMS = {
    "mean_throughput": 65.0,      # Mbps - typical 5G maritime
    "std_throughput": 35.0,       # High variance due to maritime
    "min_throughput": 1.0,        # Coverage gaps
    "max_throughput": 180.0,      # Peak 5G
    "correlation": 0.85,          # Temporal correlation
    "dead_zone_prob": 0.02,       # Probability of coverage gap
    "burst_prob": 0.05,           # Probability of high-throughput burst
    "handover_prob": 0.03,        # Probability of handover event
    "handover_duration": 5,       # Steps affected by handover
}


def generate_fjord5g_trace(
    duration_steps: int = 500,
    scenario: str = "default",
    seed: Optional[int] = None,
) -> List[float]:
    """
    Generate a Fjord5G-inspired throughput trace.
    
    Args:
        duration_steps: Number of time steps (each ~4 seconds)
        scenario: One of "default", "volatile", "stable", "challenging"
        seed: Random seed for reproducibility
        
    Returns:
        List of throughput values in Mbps
    """
    rng = np.random.default_rng(seed)
    
    # Adjust parameters based on scenario
    params = FJORD5G_PARAMS.copy()
    
    if scenario == "volatile":
        params["std_throughput"] = 50.0
        params["dead_zone_prob"] = 0.04
        params["handover_prob"] = 0.05
    elif scenario == "stable":
        params["std_throughput"] = 15.0
        params["dead_zone_prob"] = 0.01
        params["correlation"] = 0.95
    elif scenario == "challenging":
        params["mean_throughput"] = 45.0
        params["std_throughput"] = 40.0
        params["dead_zone_prob"] = 0.05
        params["min_throughput"] = 0.5
        
    trace = []
    throughput = params["mean_throughput"]
    handover_countdown = 0
    
    for step in range(duration_steps):
        # Handle handover events
        if handover_countdown > 0:
            throughput = params["min_throughput"] * rng.uniform(0.5, 2.0)
            handover_countdown -= 1
        else:
            # Correlated random walk
            innovation = rng.normal(0, params["std_throughput"])
            throughput = (
                params["correlation"] * throughput +
                (1 - params["correlation"]) * params["mean_throughput"] +
                innovation * (1 - params["correlation"])
            )
            
            # Dead zone (maritime shadowing, tunnel, etc.)
            if rng.random() < params["dead_zone_prob"]:
                throughput = params["min_throughput"]
            
            # 5G burst (optimal conditions)
            if rng.random() < params["burst_prob"]:
                throughput = rng.uniform(120, params["max_throughput"])
            
            # Handover event
            if rng.random() < params["handover_prob"]:
                handover_countdown = params["handover_duration"]
                throughput = params["min_throughput"] * 0.5
        
        # Clamp to valid range
        throughput = np.clip(throughput, params["min_throughput"], params["max_throughput"])
        trace.append(float(throughput))
    
    return trace


def generate_trace_dataset(
    n_traces: int = 100,
    duration_steps: int = 500,
    output_dir: str = "data/traces",
    seed: int = 42,
) -> str:
    """
    Generate a dataset of Fjord5G-inspired traces for training.
    
    Args:
        n_traces: Number of traces to generate
        duration_steps: Steps per trace
        output_dir: Directory to save traces
        seed: Base random seed
        
    Returns:
        Path to saved dataset
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    scenarios = ["default", "volatile", "stable", "challenging"]
    traces = []
    
    for i in range(n_traces):
        scenario = scenarios[i % len(scenarios)]
        trace = generate_fjord5g_trace(
            duration_steps=duration_steps,
            scenario=scenario,
            seed=seed + i,
        )
        traces.append({
            "id": i,
            "scenario": scenario,
            "throughput": trace,
            "duration_steps": duration_steps,
        })
    
    # Save as JSON
    dataset_path = output_path / "fjord5g_traces.json"
    with open(dataset_path, "w") as f:
        json.dump({
            "n_traces": n_traces,
            "duration_steps": duration_steps,
            "traces": traces,
        }, f)
    
    print(f"Generated {n_traces} Fjord5G traces -> {dataset_path}")
    return str(dataset_path)


def load_traces(path: str) -> List[List[float]]:
    """Load traces from JSON file."""
    with open(path) as f:
        data = json.load(f)
    return [t["throughput"] for t in data["traces"]]


class Fjord5GNetworkSimulator:
    """
    Network simulator using Fjord5G traces.
    
    Replays real-world-like throughput patterns for more realistic
    ABR simulation compared to pure random walk.
    """
    
    def __init__(
        self,
        traces: Optional[List[List[float]]] = None,
        seed: Optional[int] = None,
    ):
        """
        Initialize with traces or generate new ones.
        
        Args:
            traces: Pre-generated traces to use
            seed: Random seed for trace generation
        """
        self.rng = np.random.default_rng(seed)
        
        if traces is None:
            # Generate a set of traces
            self.traces = [
                generate_fjord5g_trace(500, scenario, seed=seed + i if seed else None)
                for i, scenario in enumerate(["default", "volatile", "stable", "challenging"] * 25)
            ]
        else:
            self.traces = traces
        
        self.reset()
    
    def reset(self):
        """Reset to beginning of a random trace."""
        self._trace = self.traces[self.rng.integers(len(self.traces))]
        self._idx = 0
        self._throughput = self._trace[0]
        return self._get_state()
    
    def step(self):
        """Advance to next trace value. Returns NetworkState-compatible object."""
        self._idx = (self._idx + 1) % len(self._trace)
        self._throughput = self._trace[self._idx]
        return self._get_state()
    
    def _get_state(self):
        """Return a NetworkState-compatible object."""
        class NetworkStateCompat:
            def __init__(self, throughput):
                self.throughput = throughput
                self.latency = 20.0
                self.is_connected = True
        return NetworkStateCompat(self._throughput)
    
    @property
    def throughput(self) -> float:
        return self._throughput
    
    def get_throughput_history(self, n_steps: int = 8) -> List[float]:
        """Get recent throughput history."""
        start = max(0, self._idx - n_steps + 1)
        history = self._trace[start:self._idx + 1]
        # Pad if needed
        while len(history) < n_steps:
            history.insert(0, self._throughput)
        return history


if __name__ == "__main__":
    # Generate dataset
    print("Generating Fjord5G trace dataset...")
    generate_trace_dataset(n_traces=100, duration_steps=500, seed=42)
    
    # Show statistics
    trace = generate_fjord5g_trace(500, "default", seed=42)
    print(f"\nSample trace statistics:")
    print(f"  Mean: {np.mean(trace):.1f} Mbps")
    print(f"  Std:  {np.std(trace):.1f} Mbps")
    print(f"  Min:  {np.min(trace):.1f} Mbps")
    print(f"  Max:  {np.max(trace):.1f} Mbps")
