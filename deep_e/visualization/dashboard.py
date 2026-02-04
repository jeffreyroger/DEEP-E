"""
Visualization Dashboard for Deep-E Framework.

Creates comprehensive matplotlib visualizations comparing agent performance:
1. Thermal trajectory plots (temperature vs time)
2. Survival time comparison (bar chart)
3. QoE vs survival trade-off (scatter plot)
4. Power breakdown (stacked area chart)
"""

from pathlib import Path
from typing import Any, Dict, List, Optional
import numpy as np

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.gridspec import GridSpec
import matplotlib.ticker as ticker

from deep_e.training.evaluate import AgentResults


# Color scheme
COLORS = {
    "deep_e": "#2E86AB",      # Blue
    "bola": "#E94F37",         # Red
    "pensieve": "#F39C12",     # Orange
    "default": "#7D8491",      # Gray
}

# Thermal zone colors
THERMAL_ZONES = {
    "safe": "#A8E6CF",         # Light green
    "warning": "#FFE066",      # Yellow
    "critical": "#FF6B6B",     # Light red
    "shutdown": "#C0392B",     # Dark red
}


def get_color(agent_name: str) -> str:
    """Get color for agent."""
    return COLORS.get(agent_name.lower(), COLORS["default"])


def plot_thermal_comparison(
    results: Dict[str, AgentResults],
    episode_idx: int = 0,
    save_path: Optional[str] = None,
    figsize: tuple = (14, 8),
) -> plt.Figure:
    """
    Plot thermal trajectories for all agents.
    
    This is the key visualization showing how Deep-E maintains stable
    temperature while baselines cause thermal runaway.
    
    Args:
        results: Dictionary of agent results
        episode_idx: Which episode to plot
        save_path: Path to save figure
        figsize: Figure size
        
    Returns:
        matplotlib Figure
    """
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=figsize, height_ratios=[3, 1])
    
    # Thermal threshold lines
    ax1.axhline(y=60, color=THERMAL_ZONES["critical"], linestyle='--', 
                alpha=0.7, label='Heating Wall (60°C)')
    ax1.axhline(y=70, color=THERMAL_ZONES["shutdown"], linestyle='--', 
                alpha=0.7, label='Thermal Shutdown (70°C)')
    ax1.axhline(y=45, color=THERMAL_ZONES["warning"], linestyle=':', 
                alpha=0.5, label='Skin Limit (45°C)')
    
    # Add thermal zone shading
    ax1.axhspan(25, 45, alpha=0.1, color=THERMAL_ZONES["safe"])
    ax1.axhspan(45, 60, alpha=0.1, color=THERMAL_ZONES["warning"])
    ax1.axhspan(60, 70, alpha=0.1, color=THERMAL_ZONES["critical"])
    ax1.axhspan(70, 80, alpha=0.15, color=THERMAL_ZONES["shutdown"])
    
    max_steps = 0
    
    # Plot each agent's temperature trajectory
    for name, r in results.items():
        if episode_idx >= len(r.episodes):
            continue
            
        episode = r.episodes[episode_idx]
        temp_history = episode.temperature_history
        steps = np.arange(len(temp_history))
        time_s = steps * 4  # 4 seconds per step
        
        max_steps = max(max_steps, len(steps))
        
        color = get_color(name)
        ax1.plot(time_s, temp_history, label=name, color=color, linewidth=2)
        
        # Mark termination point
        if episode.termination_reason == "thermal_shutdown":
            ax1.scatter([time_s[-1]], [temp_history[-1]], color=color, 
                       marker='X', s=100, zorder=5)
    
    ax1.set_xlabel('Time (seconds)', fontsize=12)
    ax1.set_ylabel('Temperature (°C)', fontsize=12)
    ax1.set_title('Thermal Trajectory Comparison', fontsize=14, fontweight='bold')
    ax1.legend(loc='upper left')
    ax1.set_ylim(25, 75)
    ax1.grid(True, alpha=0.3)
    
    # Bottom panel: Quality history
    for name, r in results.items():
        if episode_idx >= len(r.episodes):
            continue
            
        episode = r.episodes[episode_idx]
        quality_history = episode.quality_history
        steps = np.arange(len(quality_history))
        time_s = steps * 4
        
        color = get_color(name)
        ax2.plot(time_s, quality_history, label=name, color=color, 
                linewidth=1.5, alpha=0.8)
    
    ax2.set_xlabel('Time (seconds)', fontsize=12)
    ax2.set_ylabel('Bitrate (Mbps)', fontsize=12)
    ax2.set_title('Quality Selection Over Time', fontsize=12)
    ax2.grid(True, alpha=0.3)
    ax2.set_ylim(0, 15)
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Saved thermal comparison plot to {save_path}")
    
    return fig


def plot_survival_comparison(
    results: Dict[str, AgentResults],
    save_path: Optional[str] = None,
    figsize: tuple = (10, 6),
) -> plt.Figure:
    """
    Plot survival time comparison as bar chart.
    
    This shows the primary metric: how long each agent survives before
    thermal shutdown.
    """
    fig, ax = plt.subplots(figsize=figsize)
    
    agents = list(results.keys())
    survival_means = [r.mean_survival_time_s for r in results.values()]
    survival_stds = [r.std_survival_steps * 4 for r in results.values()]  # Convert to seconds
    colors = [get_color(name) for name in agents]
    
    x = np.arange(len(agents))
    bars = ax.bar(x, survival_means, yerr=survival_stds, capsize=5,
                  color=colors, edgecolor='white', linewidth=1.5)
    
    # Add value labels
    for bar, mean in zip(bars, survival_means):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
               f'{mean:.1f}s',
               ha='center', va='bottom', fontsize=11, fontweight='bold')
    
    ax.set_xlabel('Agent', fontsize=12)
    ax.set_ylabel('Survival Time (seconds)', fontsize=12)
    ax.set_title('Session Survival Time Comparison', fontsize=14, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels([name.upper() for name in agents])
    ax.grid(True, alpha=0.3, axis='y')
    
    # Add improvement annotation
    if "bola" in results and "deep_e" in results:
        bola_time = results["bola"].mean_survival_time_s
        deep_e_time = results["deep_e"].mean_survival_time_s
        improvement = (deep_e_time - bola_time) / bola_time * 100
        
        ax.annotate(f'+{improvement:.0f}%',
                   xy=(agents.index("deep_e") if "deep_e" in agents else 0, deep_e_time),
                   xytext=(0, 30),
                   textcoords='offset points',
                   ha='center',
                   fontsize=14,
                   fontweight='bold',
                   color=COLORS["deep_e"],
                   arrowprops=dict(arrowstyle='->', color=COLORS["deep_e"]))
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    
    return fig


def plot_qoe_tradeoff(
    results: Dict[str, AgentResults],
    save_path: Optional[str] = None,
    figsize: tuple = (10, 8),
) -> plt.Figure:
    """
    Plot QoE vs Survival trade-off scatter.
    
    Shows how Deep-E achieves better survival with minimal quality sacrifice.
    """
    fig, ax = plt.subplots(figsize=figsize)
    
    for name, r in results.items():
        color = get_color(name)
        
        # Plot each episode as a point
        for episode in r.episodes:
            alpha = 0.3
            ax.scatter(episode.mean_quality_mbps, episode.survival_time_s,
                      color=color, alpha=alpha, s=50, edgecolors='white')
        
        # Plot mean with larger marker
        ax.scatter(r.mean_quality_mbps, r.mean_survival_time_s,
                  color=color, s=200, edgecolors='black', linewidth=2,
                  label=f'{name} (mean)', marker='s', zorder=5)
    
    ax.set_xlabel('Mean Quality (Mbps)', fontsize=12)
    ax.set_ylabel('Survival Time (seconds)', fontsize=12)
    ax.set_title('Quality vs Survival Trade-off', fontsize=14, fontweight='bold')
    ax.legend(loc='lower right')
    ax.grid(True, alpha=0.3)
    
    # Add Pareto frontier annotation
    ax.annotate('Better →', xy=(0.95, 0.5), xycoords='axes fraction',
               fontsize=10, ha='center', color='gray')
    ax.annotate('↑ Better', xy=(0.5, 0.95), xycoords='axes fraction',
               fontsize=10, ha='center', color='gray')
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    
    return fig


def plot_power_breakdown(
    results: Dict[str, AgentResults],
    episode_idx: int = 0,
    save_path: Optional[str] = None,
    figsize: tuple = (14, 6),
) -> plt.Figure:
    """
    Plot power consumption breakdown over time.
    
    Shows P_dec, P_radio, P_leak components as stacked area chart.
    """
    n_agents = len(results)
    fig, axes = plt.subplots(1, n_agents, figsize=figsize, sharey=True)
    
    if n_agents == 1:
        axes = [axes]
    
    for ax, (name, r) in zip(axes, results.items()):
        if episode_idx >= len(r.episodes):
            continue
            
        episode = r.episodes[episode_idx]
        power_history = episode.power_history
        steps = np.arange(len(power_history))
        time_s = steps * 4
        
        # For this visualization, we just show total power
        # In full implementation, would decompose into P_dec, P_radio, P_leak
        ax.fill_between(time_s, power_history, alpha=0.7, 
                       color=get_color(name), label='Total Power')
        ax.plot(time_s, power_history, color=get_color(name), linewidth=1)
        
        ax.set_xlabel('Time (seconds)', fontsize=11)
        ax.set_title(name.upper(), fontsize=12, fontweight='bold')
        ax.set_ylim(0, 10)
        ax.grid(True, alpha=0.3)
    
    axes[0].set_ylabel('Power (Watts)', fontsize=11)
    fig.suptitle('Power Consumption Over Time', fontsize=14, fontweight='bold')
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    
    return fig


def plot_temperature_distribution(
    results: Dict[str, AgentResults],
    save_path: Optional[str] = None,
    figsize: tuple = (10, 6),
) -> plt.Figure:
    """
    Plot temperature distribution histograms for each agent.
    """
    fig, ax = plt.subplots(figsize=figsize)
    
    bins = np.linspace(25, 75, 50)
    
    for name, r in results.items():
        # Collect all temperatures across episodes
        all_temps = []
        for episode in r.episodes:
            all_temps.extend(episode.temperature_history)
        
        color = get_color(name)
        ax.hist(all_temps, bins=bins, alpha=0.5, label=name, 
                color=color, edgecolor='white')
    
    # Threshold lines
    ax.axvline(x=60, color=THERMAL_ZONES["critical"], linestyle='--', 
               linewidth=2, label='Heating Wall')
    ax.axvline(x=70, color=THERMAL_ZONES["shutdown"], linestyle='--', 
               linewidth=2, label='Shutdown')
    
    ax.set_xlabel('Temperature (°C)', fontsize=12)
    ax.set_ylabel('Frequency', fontsize=12)
    ax.set_title('Temperature Distribution by Agent', fontsize=14, fontweight='bold')
    ax.legend()
    ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    
    return fig


def create_dashboard(
    results: Dict[str, AgentResults],
    save_dir: str = "results/plots",
    show: bool = True,
) -> Dict[str, plt.Figure]:
    """
    Create comprehensive visualization dashboard.
    
    Generates all plots and optionally saves them.
    
    Args:
        results: Agent evaluation results
        save_dir: Directory to save plots
        show: Whether to display plots
        
    Returns:
        Dictionary of figure objects
    """
    save_path = Path(save_dir)
    save_path.mkdir(parents=True, exist_ok=True)
    
    figures = {}
    
    # 1. Thermal trajectory comparison
    print("Creating thermal trajectory plot...")
    figures["thermal"] = plot_thermal_comparison(
        results,
        save_path=str(save_path / "thermal_trajectory.png"),
    )
    
    # 2. Survival time comparison
    print("Creating survival comparison plot...")
    figures["survival"] = plot_survival_comparison(
        results,
        save_path=str(save_path / "survival_comparison.png"),
    )
    
    # 3. QoE vs Survival trade-off
    print("Creating QoE trade-off plot...")
    figures["qoe_tradeoff"] = plot_qoe_tradeoff(
        results,
        save_path=str(save_path / "qoe_tradeoff.png"),
    )
    
    # 4. Power breakdown
    print("Creating power breakdown plot...")
    figures["power"] = plot_power_breakdown(
        results,
        save_path=str(save_path / "power_breakdown.png"),
    )
    
    # 5. Temperature distribution
    print("Creating temperature distribution plot...")
    figures["temp_dist"] = plot_temperature_distribution(
        results,
        save_path=str(save_path / "temperature_distribution.png"),
    )
    
    print(f"\nDashboard saved to {save_path}/")
    
    if show:
        plt.show()
    
    return figures


def create_summary_figure(
    results: Dict[str, AgentResults],
    save_path: Optional[str] = None,
    figsize: tuple = (16, 12),
) -> plt.Figure:
    """
    Create a single summary figure with all key visualizations.
    
    This is the main figure for the paper/presentation.
    """
    fig = plt.figure(figsize=figsize)
    gs = GridSpec(2, 2, figure=fig, hspace=0.3, wspace=0.25)
    
    # Top-left: Thermal trajectory
    ax1 = fig.add_subplot(gs[0, 0])
    
    # Threshold lines
    ax1.axhline(y=60, color=THERMAL_ZONES["critical"], linestyle='--', 
                alpha=0.7, label='Heating Wall')
    ax1.axhline(y=70, color=THERMAL_ZONES["shutdown"], linestyle='--', 
                alpha=0.7, label='Shutdown')
    
    for name, r in results.items():
        if r.episodes:
            episode = r.episodes[0]
            temp_history = episode.temperature_history
            time_s = np.arange(len(temp_history)) * 4
            ax1.plot(time_s, temp_history, label=name, 
                    color=get_color(name), linewidth=2)
    
    ax1.set_xlabel('Time (s)')
    ax1.set_ylabel('Temperature (°C)')
    ax1.set_title('(a) Thermal Trajectory', fontweight='bold')
    ax1.legend(loc='upper left', fontsize=9)
    ax1.set_ylim(25, 75)
    ax1.grid(True, alpha=0.3)
    
    # Top-right: Survival comparison
    ax2 = fig.add_subplot(gs[0, 1])
    agents = list(results.keys())
    survival_means = [r.mean_survival_time_s for r in results.values()]
    colors = [get_color(name) for name in agents]
    x = np.arange(len(agents))
    bars = ax2.bar(x, survival_means, color=colors, edgecolor='white')
    for bar, mean in zip(bars, survival_means):
        ax2.text(bar.get_x() + bar.get_width()/2., mean + 5,
               f'{mean:.0f}s', ha='center', fontsize=10, fontweight='bold')
    ax2.set_xticks(x)
    ax2.set_xticklabels([n.upper() for n in agents])
    ax2.set_ylabel('Survival Time (s)')
    ax2.set_title('(b) Session Survival', fontweight='bold')
    ax2.grid(True, alpha=0.3, axis='y')
    
    # Bottom-left: QoE trade-off
    ax3 = fig.add_subplot(gs[1, 0])
    for name, r in results.items():
        ax3.scatter(r.mean_quality_mbps, r.mean_survival_time_s,
                   color=get_color(name), s=200, edgecolors='black',
                   linewidth=2, label=name, marker='s', zorder=5)
    ax3.set_xlabel('Mean Quality (Mbps)')
    ax3.set_ylabel('Survival Time (s)')
    ax3.set_title('(c) Quality vs Survival', fontweight='bold')
    ax3.legend()
    ax3.grid(True, alpha=0.3)
    
    # Bottom-right: Temperature distribution
    ax4 = fig.add_subplot(gs[1, 1])
    bins = np.linspace(25, 75, 30)
    for name, r in results.items():
        all_temps = []
        for episode in r.episodes:
            all_temps.extend(episode.temperature_history)
        ax4.hist(all_temps, bins=bins, alpha=0.5, label=name, 
                color=get_color(name))
    ax4.axvline(x=60, color='red', linestyle='--', linewidth=2)
    ax4.set_xlabel('Temperature (°C)')
    ax4.set_ylabel('Frequency')
    ax4.set_title('(d) Temperature Distribution', fontweight='bold')
    ax4.legend()
    ax4.grid(True, alpha=0.3)
    
    fig.suptitle('Deep-E: Hardware-Aware ABR Streaming Results', 
                 fontsize=16, fontweight='bold', y=0.98)
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Summary figure saved to {save_path}")
    
    return fig
