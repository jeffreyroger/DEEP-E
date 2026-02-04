"""
Evaluation module for Deep-E framework.

Provides comprehensive evaluation and comparison of ABR agents:
- Survival time (primary metric)
- Temperature profiles
- QoE metrics (quality, rebuffering)
- Statistical analysis
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Type
import numpy as np
import json
from tqdm import tqdm

from deep_e.config import Config, get_config
from deep_e.envs.abr_env import ABREnv
from deep_e.agents.base_agent import BaseAgent
from deep_e.agents.bola import BOLAAgent
from deep_e.agents.pensieve import PensieveAgent
from deep_e.agents.deep_e_agent import DeepEAgent
from deep_e.agents.thermal_echo_agent import ThermalEchoAgent


@dataclass
class EpisodeMetrics:
    """Metrics collected from a single episode."""
    survival_steps: int
    survival_time_s: float
    chunks_downloaded: int
    mean_quality_mbps: float
    total_rebuffer_s: float
    mean_temperature: float
    max_temperature: float
    final_battery_soc: float
    heating_wall_violations: int
    termination_reason: str
    temperature_history: List[float]
    quality_history: List[float]
    power_history: List[float]


@dataclass
class AgentResults:
    """Aggregated results for an agent across multiple episodes."""
    agent_name: str
    n_episodes: int
    
    # Survival metrics
    mean_survival_steps: float
    std_survival_steps: float
    mean_survival_time_s: float
    
    # Quality metrics
    mean_quality_mbps: float
    mean_rebuffer_s: float
    
    # Thermal metrics
    mean_temperature: float
    mean_max_temperature: float
    mean_heating_wall_violations: float
    
    # Battery metrics
    mean_final_battery_soc: float
    
    # Termination analysis
    thermal_shutdown_rate: float
    video_complete_rate: float
    
    # Raw episode data
    episodes: List[EpisodeMetrics]


def evaluate_agent(
    agent: BaseAgent,
    config: Optional[Config] = None,
    n_episodes: int = 10,
    seed: int = 42,
    verbose: bool = True,
) -> AgentResults:
    """
    Evaluate an ABR agent over multiple episodes.
    
    Args:
        agent: Agent to evaluate
        config: Environment configuration
        n_episodes: Number of evaluation episodes
        seed: Random seed for reproducibility
        verbose: Whether to show progress bar
        
    Returns:
        AgentResults with comprehensive metrics
    """
    config = config or get_config()
    episodes: List[EpisodeMetrics] = []
    
    iterator = range(n_episodes)
    if verbose:
        iterator = tqdm(iterator, desc=f"Evaluating {agent.name}")
    
    for ep in iterator:
        env = ABREnv(config=config, seed=seed + ep)
        obs, info = env.reset()
        agent.reset()
        
        done = False
        temperature_history = []
        quality_history = []
        power_history = []
        
        while not done:
            action = agent.select_action(obs, info)
            obs, reward, terminated, truncated, info = env.step(action)
            done = terminated or truncated
            
            # Collect histories
            temperature_history.append(info["temperature"])
            if env.quality_history:
                quality_history.append(env.quality_history[-1])
            if env.power_history:
                power_history.append(env.power_history[-1].P_total)
        
        # Collect episode metrics
        metrics = env.get_metrics()
        episode = EpisodeMetrics(
            survival_steps=metrics["survival_steps"],
            survival_time_s=metrics["survival_time_s"],
            chunks_downloaded=metrics["chunks_downloaded"],
            mean_quality_mbps=metrics["mean_quality_mbps"],
            total_rebuffer_s=metrics["total_rebuffer_s"],
            mean_temperature=metrics["mean_temperature"],
            max_temperature=metrics["max_temperature"],
            final_battery_soc=metrics["final_battery_soc"],
            heating_wall_violations=metrics["heating_wall_violations"],
            termination_reason=info.get("termination_reason", "unknown"),
            temperature_history=temperature_history,
            quality_history=quality_history,
            power_history=power_history,
        )
        episodes.append(episode)
        
        env.close()
    
    # Aggregate metrics
    survival_steps = [e.survival_steps for e in episodes]
    termination_reasons = [e.termination_reason for e in episodes]
    
    results = AgentResults(
        agent_name=agent.name,
        n_episodes=n_episodes,
        mean_survival_steps=np.mean(survival_steps),
        std_survival_steps=np.std(survival_steps),
        mean_survival_time_s=np.mean([e.survival_time_s for e in episodes]),
        mean_quality_mbps=np.mean([e.mean_quality_mbps for e in episodes]),
        mean_rebuffer_s=np.mean([e.total_rebuffer_s for e in episodes]),
        mean_temperature=np.mean([e.mean_temperature for e in episodes]),
        mean_max_temperature=np.mean([e.max_temperature for e in episodes]),
        mean_heating_wall_violations=np.mean([e.heating_wall_violations for e in episodes]),
        mean_final_battery_soc=np.mean([e.final_battery_soc for e in episodes]),
        thermal_shutdown_rate=sum(1 for r in termination_reasons if r == "thermal_shutdown") / n_episodes,
        video_complete_rate=sum(1 for r in termination_reasons if r == "video_complete") / n_episodes,
        episodes=episodes,
    )
    
    return results


def evaluate_agents(
    agent_names: List[str] = ["deep_e", "bola", "pensieve"],
    config: Optional[Config] = None,
    n_episodes: int = 10,
    seed: int = 42,
    verbose: bool = True,
) -> Dict[str, AgentResults]:
    """
    Evaluate multiple agents for comparison.
    
    Args:
        agent_names: List of agent names to evaluate
        config: Environment configuration
        n_episodes: Number of episodes per agent
        seed: Random seed
        verbose: Whether to show progress
        
    Returns:
        Dictionary mapping agent name to results
    """
    config = config or get_config()
    bitrates = config.network.bitrates
    
    agents = {
        "deep_e": DeepEAgent(bitrates=bitrates, sigma=config.device.sigma, use_neural=False),
        "thermal_echo": ThermalEchoAgent(bitrates=bitrates, sigma=config.device.sigma, use_neural=False),
        "bola": BOLAAgent(bitrates=bitrates),
        "pensieve": PensieveAgent(bitrates=bitrates),
    }
    
    results = {}
    for name in agent_names:
        if name.lower() in agents:
            agent = agents[name.lower()]
            results[name] = evaluate_agent(
                agent=agent,
                config=config,
                n_episodes=n_episodes,
                seed=seed,
                verbose=verbose,
            )
    
    return results


def compare_agents(
    results: Dict[str, AgentResults],
    baseline: str = "bola",
) -> Dict[str, Any]:
    """
    Compare agent performance relative to baseline.
    
    Args:
        results: Dictionary of agent results
        baseline: Name of baseline agent for comparison
        
    Returns:
        Comparison statistics
    """
    if baseline not in results:
        raise ValueError(f"Baseline '{baseline}' not in results")
    
    base = results[baseline]
    comparison = {}
    
    for name, r in results.items():
        if name == baseline:
            continue
        
        # Survival improvement
        survival_improvement = (r.mean_survival_time_s - base.mean_survival_time_s) / base.mean_survival_time_s * 100
        
        # Temperature improvement (lower is better)
        temp_improvement = (base.mean_max_temperature - r.mean_max_temperature)
        
        # Quality difference
        quality_diff = r.mean_quality_mbps - base.mean_quality_mbps
        
        comparison[name] = {
            "survival_improvement_pct": survival_improvement,
            "temperature_reduction_C": temp_improvement,
            "quality_difference_mbps": quality_diff,
            "thermal_shutdown_reduction": base.thermal_shutdown_rate - r.thermal_shutdown_rate,
        }
    
    return comparison


def print_comparison_table(results: Dict[str, AgentResults]):
    """Print formatted comparison table."""
    print("\n" + "=" * 80)
    print("AGENT COMPARISON RESULTS")
    print("=" * 80)
    
    headers = ["Agent", "Survival (s)", "Max Temp (°C)", "Quality (Mbps)", 
               "Rebuffer (s)", "Thermal Shutdown %"]
    
    # Print header
    print(f"{'Agent':<15} {'Survival (s)':<15} {'Max Temp (°C)':<15} "
          f"{'Quality (Mbps)':<15} {'Rebuffer (s)':<15} {'Shutdown %':<12}")
    print("-" * 80)
    
    for name, r in results.items():
        print(f"{name:<15} {r.mean_survival_time_s:<15.1f} {r.mean_max_temperature:<15.1f} "
              f"{r.mean_quality_mbps:<15.2f} {r.mean_rebuffer_s:<15.2f} "
              f"{r.thermal_shutdown_rate * 100:<12.1f}")
    
    print("=" * 80)
    
    # Compare to BOLA baseline
    if "bola" in results and "deep_e" in results:
        bola = results["bola"]
        deep_e = results["deep_e"]
        
        survival_pct = (deep_e.mean_survival_time_s - bola.mean_survival_time_s) / bola.mean_survival_time_s * 100
        temp_diff = bola.mean_max_temperature - deep_e.mean_max_temperature
        
        print(f"\nDeep-E vs BOLA:")
        print(f"  Survival improvement: {survival_pct:+.1f}%")
        print(f"  Temperature reduction: {temp_diff:+.1f}°C")
        print(f"  Thermal shutdown reduction: {(bola.thermal_shutdown_rate - deep_e.thermal_shutdown_rate) * 100:.1f}%")


def save_results(
    results: Dict[str, AgentResults],
    path: str = "results/evaluation.json",
):
    """Save evaluation results to JSON."""
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Convert to serializable format
    data = {}
    for name, r in results.items():
        data[name] = {
            "agent_name": r.agent_name,
            "n_episodes": r.n_episodes,
            "mean_survival_steps": r.mean_survival_steps,
            "std_survival_steps": r.std_survival_steps,
            "mean_survival_time_s": r.mean_survival_time_s,
            "mean_quality_mbps": r.mean_quality_mbps,
            "mean_rebuffer_s": r.mean_rebuffer_s,
            "mean_temperature": r.mean_temperature,
            "mean_max_temperature": r.mean_max_temperature,
            "mean_heating_wall_violations": r.mean_heating_wall_violations,
            "mean_final_battery_soc": r.mean_final_battery_soc,
            "thermal_shutdown_rate": r.thermal_shutdown_rate,
            "video_complete_rate": r.video_complete_rate,
        }
    
    with open(output_path, "w") as f:
        json.dump(data, f, indent=2)
    
    print(f"Results saved to {output_path}")
