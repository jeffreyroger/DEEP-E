#!/usr/bin/env python3
"""
Deep-E: Hardware-Aware ABR Streaming Framework

Main entry point for training, evaluation, and visualization.

Usage:
    python main.py train --device smartphone --episodes 1000
    python main.py evaluate --agents deep_e,bola,pensieve --episodes 10
    python main.py dashboard --results results/
    python main.py demo  # Quick demonstration
"""

import argparse
import sys
from pathlib import Path


def cmd_train(args):
    """Train Deep-E agent."""
    from deep_e.training.train import train_deep_e, TrainingConfig
    from deep_e.config import get_config
    
    config = get_config(args.device)
    training_config = TrainingConfig(
        total_timesteps=args.timesteps,
        save_path=args.output,
    )
    
    result = train_deep_e(
        config=config,
        training_config=training_config,
        device_type=args.device,
        seed=args.seed,
        verbose=1 if not args.quiet else 0,
        use_thermal_echo=args.use_thermal_echo,
    )
    
    print(f"\nTraining complete: {result}")


def cmd_evaluate(args):
    """Evaluate and compare agents."""
    from deep_e.training.evaluate import (
        evaluate_agents, 
        print_comparison_table,
        save_results,
    )
    from deep_e.config import get_config
    
    config = get_config(args.device)
    
    agent_names = [a.strip() for a in args.agents.split(",")]
    
    print(f"Evaluating agents: {agent_names}")
    print(f"Device type: {args.device}")
    print(f"Episodes per agent: {args.episodes}")
    print()
    
    results = evaluate_agents(
        agent_names=agent_names,
        config=config,
        n_episodes=args.episodes,
        seed=args.seed,
        verbose=not args.quiet,
    )
    
    # Print results table
    print_comparison_table(results)
    
    # Save results
    output_path = Path(args.output) / "evaluation.json"
    save_results(results, str(output_path))
    
    return results


def cmd_dashboard(args):
    """Generate visualization dashboard."""
    from deep_e.visualization.dashboard import create_dashboard, create_summary_figure
    from deep_e.training.evaluate import evaluate_agents
    from deep_e.config import get_config
    import json
    
    # If results file provided, load it
    results_path = Path(args.results) / "evaluation.json"
    
    if results_path.exists():
        print(f"Loading results from {results_path}")
        # Would need to reconstruct AgentResults from JSON
        # For now, re-run evaluation
    
    # Run quick evaluation for visualization
    print("Running evaluation for visualization...")
    config = get_config(args.device)
    
    results = evaluate_agents(
        agent_names=["deep_e", "bola", "pensieve"],
        config=config,
        n_episodes=args.episodes,
        seed=args.seed,
        verbose=True,
    )
    
    # Create dashboard
    output_dir = Path(args.output)
    figures = create_dashboard(
        results,
        save_dir=str(output_dir),
        show=not args.no_show,
    )
    
    # Create summary figure
    create_summary_figure(
        results,
        save_path=str(output_dir / "summary.png"),
    )
    
    print(f"\nDashboard created in {output_dir}/")


def cmd_demo(args):
    """Run a quick demonstration."""
    print("=" * 60)
    print("Deep-E: Hardware-Aware ABR Streaming Demo")
    print("=" * 60)
    print()
    
    from deep_e.config import get_config, DEVICE_PROFILES
    from deep_e.envs.abr_env import ABREnv
    from deep_e.agents.bola import BOLAAgent
    from deep_e.agents.pensieve import PensieveAgent
    from deep_e.agents.deep_e_agent import DeepEAgent
    from deep_e.agents.thermal_echo_agent import ThermalEchoAgent
    
    config = get_config("smartphone")
    bitrates = config.network.bitrates
    
    print("Configuration:")
    print(f"  Device: Smartphone")
    print(f"  Thermal R_th: {config.device.R_th} K/W")
    print(f"  Thermal C_th: {config.device.C_th} J/K")
    print(f"  Heating Wall: {config.thermal.T_heating_wall}°C")
    print(f"  Bitrates: {bitrates}")
    print()
    
    # Create agents
    agents = {
        "BOLA": BOLAAgent(bitrates=bitrates),
        "Pensieve": PensieveAgent(bitrates=bitrates),
        "Deep-E": DeepEAgent(bitrates=bitrates, sigma=config.device.sigma, use_neural=False),
        "ThermalEcho": ThermalEchoAgent(bitrates=bitrates, sigma=config.device.sigma, use_neural=False),
    }
    
    # Run single episode for each agent
    print("Running single episode for each agent...")
    print("-" * 60)
    
    for name, agent in agents.items():
        env = ABREnv(config=config, seed=42)
        obs, info = env.reset()
        agent.reset()
        
        done = False
        while not done:
            action = agent.select_action(obs, info)
            obs, reward, terminated, truncated, info = env.step(action)
            done = terminated or truncated
        
        metrics = env.get_metrics()
        
        print(f"\n{name}:")
        print(f"  Survival: {metrics['survival_time_s']:.1f}s ({metrics['survival_steps']} steps)")
        print(f"  Max Temperature: {metrics['max_temperature']:.1f}°C")
        print(f"  Mean Quality: {metrics['mean_quality_mbps']:.2f} Mbps")
        print(f"  Total Rebuffer: {metrics['total_rebuffer_s']:.2f}s")
        print(f"  Termination: {info.get('termination_reason', 'unknown')}")
        
        env.close()
    
    print()
    print("=" * 60)
    print("Demo complete! Run 'python main.py evaluate' for full comparison.")
    print("=" * 60)


def main():
    parser = argparse.ArgumentParser(
        description="Deep-E: Hardware-Aware ABR Streaming Framework",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py demo                     # Quick demonstration
  python main.py evaluate                 # Compare all agents
  python main.py train --timesteps 50000  # Train Deep-E agent
  python main.py dashboard                # Generate visualizations
        """,
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Command to run")
    
    # Train command
    train_parser = subparsers.add_parser("train", help="Train Deep-E agent")
    train_parser.add_argument("--device", type=str, default="smartphone",
                             choices=["smartphone", "tablet", "foldable_folded", "foldable_open"],
                             help="Device type for ATS")
    train_parser.add_argument("--timesteps", type=int, default=100000,
                             help="Total training timesteps")
    train_parser.add_argument("--output", type=str, default="results/models",
                             help="Output directory")
    train_parser.add_argument("--seed", type=int, default=42, help="Random seed")
    train_parser.add_argument("--quiet", action="store_true", help="Reduce output")
    train_parser.add_argument("--use-thermal-echo", action="store_true", help="Train with ThermalEcho wrapper")
    
    # Evaluate command
    eval_parser = subparsers.add_parser("evaluate", help="Evaluate agents")
    eval_parser.add_argument("--agents", type=str, default="deep_e,bola,pensieve",
                            help="Comma-separated agent names")
    eval_parser.add_argument("--episodes", type=int, default=10,
                            help="Episodes per agent")
    eval_parser.add_argument("--device", type=str, default="smartphone",
                            help="Device type")
    eval_parser.add_argument("--output", type=str, default="results",
                            help="Output directory")
    eval_parser.add_argument("--seed", type=int, default=42, help="Random seed")
    eval_parser.add_argument("--quiet", action="store_true", help="Reduce output")
    
    # Dashboard command
    dash_parser = subparsers.add_parser("dashboard", help="Generate visualizations")
    dash_parser.add_argument("--results", type=str, default="results",
                            help="Results directory")
    dash_parser.add_argument("--output", type=str, default="results/plots",
                            help="Output directory for plots")
    dash_parser.add_argument("--device", type=str, default="smartphone",
                            help="Device type")
    dash_parser.add_argument("--episodes", type=int, default=5,
                            help="Episodes for visualization")
    dash_parser.add_argument("--seed", type=int, default=42, help="Random seed")
    dash_parser.add_argument("--no-show", action="store_true",
                            help="Don't display plots")
    
    # Demo command
    demo_parser = subparsers.add_parser("demo", help="Quick demonstration")
    
    args = parser.parse_args()
    
    if args.command is None:
        parser.print_help()
        return
    
    if args.command == "train":
        cmd_train(args)
    elif args.command == "evaluate":
        cmd_evaluate(args)
    elif args.command == "dashboard":
        cmd_dashboard(args)
    elif args.command == "demo":
        cmd_demo(args)


if __name__ == "__main__":
    main()
