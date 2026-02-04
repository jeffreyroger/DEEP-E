#!/usr/bin/env python3
"""
Train Deep-E Neural Agent to Match Paper Results.

This script trains the Deep-E agent using PPO to achieve the paper's claims:
- 107% survival improvement over BOLA
- 50.7°C stable operating temperature
- ~162.6 steps (~10.8 minutes) survival time

Uses Fjord5G-inspired network traces for realistic simulation.
"""

import os
import sys
import json
from pathlib import Path
from datetime import datetime

# Suppress TensorFlow warnings
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'

import numpy as np

try:
    import torch
    from stable_baselines3 import PPO
    from stable_baselines3.common.callbacks import BaseCallback, EvalCallback, CheckpointCallback
    from stable_baselines3.common.vec_env import DummyVecEnv, SubprocVecEnv
    from stable_baselines3.common.monitor import Monitor
    from stable_baselines3.common.utils import set_random_seed
    SB3_AVAILABLE = True
except ImportError:
    print("ERROR: stable-baselines3 and torch are required!")
    print("Run: pip install stable-baselines3 torch")
    sys.exit(1)

from deep_e.config import get_config
from deep_e.envs.abr_env import ABREnv, ABREnvConfig


class ThermalTrainingCallback(BaseCallback):
    """
    Custom callback for logging thermal-specific metrics.
    
    Tracks temperature, survival, and detects when agent learns
    to avoid the Heating Wall.
    """
    
    def __init__(self, target_temp: float = 50.7, verbose: int = 0):
        super().__init__(verbose)
        self.target_temp = target_temp
        self.episode_temps = []
        self.episode_survivals = []
        self.best_mean_temp = 100.0
        
    def _on_step(self) -> bool:
        infos = self.locals.get("infos", [])
        for info in infos:
            if "temperature" in info:
                self.episode_temps.append(info["temperature"])
        return True
    
    def _on_rollout_end(self) -> None:
        if self.episode_temps:
            mean_temp = np.mean(self.episode_temps)
            max_temp = np.max(self.episode_temps)
            
            self.logger.record("thermal/mean_temp", mean_temp)
            self.logger.record("thermal/max_temp", max_temp)
            self.logger.record("thermal/target_temp", self.target_temp)
            self.logger.record("thermal/temp_gap", mean_temp - self.target_temp)
            
            if mean_temp < self.best_mean_temp:
                self.best_mean_temp = mean_temp
                self.logger.record("thermal/best_mean_temp", self.best_mean_temp)
            
            self.episode_temps = []


def make_env(config, env_config, rank: int = 0, seed: int = 42, use_fjord5g: bool = True):
    """Create a monitored environment."""
    def _init():
        env = ABREnv(
            config=config, 
            env_config=env_config, 
            seed=seed + rank,
            use_fjord5g=use_fjord5g,
        )
        return env
    return _init


def train_deep_e_for_paper_replication(
    total_timesteps: int = 200_000,
    n_envs: int = 4,
    seed: int = 42,
    output_dir: str = "results/training",
):
    """
    Train Deep-E agent to replicate paper results.
    
    Paper targets:
    - Deep-E survival: ~10.8 min (162.6 steps)
    - Baseline survival: ~5 min
    - Deep-E max temp: 50.7°C
    - Improvement: 107%
    """
    print("=" * 70)
    print("DEEP-E NEURAL NETWORK TRAINING")
    print("=" * 70)
    print(f"Target: Replicate paper's 107% survival improvement")
    print(f"Total timesteps: {total_timesteps:,}")
    print(f"Parallel environments: {n_envs}")
    print()
    
    # Setup output directory
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Configuration matching paper scenario
    config = get_config("smartphone")
    
    # Paper-matching thermal stress
    config.thermal.T_ambient = 32.0
    config.power.k_dec = 0.85
    config.power.P_radio_active = 3.5
    config.power.P_leak_base = 0.2
    
    env_config = ABREnvConfig(
        max_steps=300,
        video_length=300,
        T_shutdown=70.0,
        # Reward tuning for better thermal awareness
        power_weight=0.2,           # Increased power penalty
        heating_wall_penalty=15.0,  # Stronger wall penalty
    )
    
    # Create vectorized environment with Fjord5G traces
    print("Creating environments with Fjord5G traces...")
    env = DummyVecEnv([
        make_env(config, env_config, i, seed, use_fjord5g=True) 
        for i in range(n_envs)
    ])
    
    # Create evaluation environment
    eval_env = DummyVecEnv([
        make_env(config, env_config, 0, seed + 1000, use_fjord5g=True)
    ])
    
    # PPO hyperparameters tuned for thermal awareness
    model = PPO(
        "MlpPolicy",
        env,
        learning_rate=3e-4,
        n_steps=2048,
        batch_size=256,
        n_epochs=10,
        gamma=0.99,
        gae_lambda=0.95,
        clip_range=0.2,
        ent_coef=0.01,  # Encourage exploration
        vf_coef=0.5,
        max_grad_norm=0.5,
        policy_kwargs={
            "net_arch": dict(pi=[128, 128], vf=[128, 128]),
        },
        verbose=1,
        seed=seed,
        # tensorboard_log disabled - not installed
    )
    
    # Callbacks
    thermal_callback = ThermalTrainingCallback(target_temp=50.7)
    checkpoint_callback = CheckpointCallback(
        save_freq=10000,
        save_path=str(output_path / "checkpoints"),
        name_prefix="deep_e",
    )
    eval_callback = EvalCallback(
        eval_env,
        best_model_save_path=str(output_path / "best_model"),
        log_path=str(output_path / "eval_logs"),
        eval_freq=5000,
        n_eval_episodes=10,
        deterministic=True,
    )
    
    # Train!
    print("\nStarting training...")
    print("-" * 70)
    
    start_time = datetime.now()
    
    model.learn(
        total_timesteps=total_timesteps,
        callback=[thermal_callback, checkpoint_callback, eval_callback],
        progress_bar=False,  # Disabled - requires tqdm/rich
    )
    
    training_time = datetime.now() - start_time
    
    # Save final model
    final_model_path = output_path / "deep_e_final"
    model.save(str(final_model_path))
    print(f"\nModel saved to: {final_model_path}")
    
    # Save training info
    info = {
        "total_timesteps": total_timesteps,
        "training_time_seconds": training_time.total_seconds(),
        "seed": seed,
        "n_envs": n_envs,
        "best_mean_temp": thermal_callback.best_mean_temp,
        "config": {
            "T_ambient": config.thermal.T_ambient,
            "k_dec": config.power.k_dec,
            "P_radio": config.power.P_radio_active,
        }
    }
    with open(output_path / "training_info.json", "w") as f:
        json.dump(info, f, indent=2)
    
    print(f"\nTraining completed in {training_time}")
    print(f"Best mean temperature achieved: {thermal_callback.best_mean_temp:.1f}°C")
    
    # Cleanup
    env.close()
    eval_env.close()
    
    return str(final_model_path)


def evaluate_trained_model(model_path: str, n_episodes: int = 20):
    """
    Evaluate trained model against baselines.
    """
    from deep_e.agents.bola import BOLAAgent
    from deep_e.agents.pensieve import PensieveAgent
    
    print("\n" + "=" * 70)
    print("EVALUATING TRAINED MODEL VS BASELINES")
    print("=" * 70)
    
    # Load model
    model = PPO.load(model_path)
    
    # Configuration
    config = get_config("smartphone")
    config.thermal.T_ambient = 32.0
    config.power.k_dec = 0.85
    config.power.P_radio_active = 3.5
    config.power.P_leak_base = 0.2
    
    env_config = ABREnvConfig(
        max_steps=300,
        video_length=300,
        T_shutdown=70.0,
    )
    
    bitrates = config.network.bitrates
    
    results = {}
    
    # Evaluate baselines
    for name, agent in [
        ("BOLA", BOLAAgent(bitrates=bitrates)),
        ("Pensieve", PensieveAgent(bitrates=bitrates)),
    ]:
        survivals = []
        max_temps = []
        shutdowns = 0
        
        for ep in range(n_episodes):
            env = ABREnv(config=config, env_config=env_config, seed=ep, use_fjord5g=True)
            obs, info = env.reset()
            agent.reset()
            
            done = False
            while not done:
                action = agent.select_action(obs, info)
                obs, _, terminated, truncated, info = env.step(action)
                done = terminated or truncated
            
            metrics = env.get_metrics()
            survivals.append(metrics["survival_time_s"])
            max_temps.append(metrics["max_temperature"])
            if info.get("termination_reason") == "thermal_shutdown":
                shutdowns += 1
            env.close()
        
        results[name] = {
            "survival_min": np.mean(survivals) / 60,
            "survival_steps": np.mean(survivals) / 4,
            "max_temp": np.mean(max_temps),
            "shutdown_rate": shutdowns / n_episodes * 100,
        }
        print(f"{name}: {results[name]['survival_min']:.1f} min, {results[name]['max_temp']:.1f}°C, {results[name]['shutdown_rate']:.0f}% shutdown")
    
    # Evaluate trained Deep-E
    survivals = []
    max_temps = []
    shutdowns = 0
    
    for ep in range(n_episodes):
        env = ABREnv(config=config, env_config=env_config, seed=ep, use_fjord5g=True)
        obs, info = env.reset()
        
        done = False
        while not done:
            action, _ = model.predict(obs, deterministic=True)
            obs, _, terminated, truncated, info = env.step(action)
            done = terminated or truncated
        
        metrics = env.get_metrics()
        survivals.append(metrics["survival_time_s"])
        max_temps.append(metrics["max_temperature"])
        if info.get("termination_reason") == "thermal_shutdown":
            shutdowns += 1
        env.close()
    
    results["Deep-E (Trained)"] = {
        "survival_min": np.mean(survivals) / 60,
        "survival_steps": np.mean(survivals) / 4,
        "max_temp": np.mean(max_temps),
        "shutdown_rate": shutdowns / n_episodes * 100,
    }
    print(f"Deep-E (Trained): {results['Deep-E (Trained)']['survival_min']:.1f} min, {results['Deep-E (Trained)']['max_temp']:.1f}°C, {results['Deep-E (Trained)']['shutdown_rate']:.0f}% shutdown")
    
    # Calculate improvement
    bola_survival = results["BOLA"]["survival_min"]
    deepe_survival = results["Deep-E (Trained)"]["survival_min"]
    improvement = (deepe_survival - bola_survival) / bola_survival * 100
    
    print("\n" + "=" * 70)
    print("PAPER REPLICATION RESULTS")
    print("=" * 70)
    print(f"\nSurvival improvement: {improvement:.0f}% (Paper target: 107%)")
    print(f"Deep-E max temp: {results['Deep-E (Trained)']['max_temp']:.1f}°C (Paper target: 50.7°C)")
    print(f"Baseline shutdown rate: {results['BOLA']['shutdown_rate']:.0f}%")
    print(f"Deep-E shutdown rate: {results['Deep-E (Trained)']['shutdown_rate']:.0f}%")
    
    return results


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Train Deep-E for paper replication")
    parser.add_argument("--timesteps", type=int, default=200000, help="Training timesteps")
    parser.add_argument("--envs", type=int, default=4, help="Parallel environments")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    parser.add_argument("--output", type=str, default="results/training", help="Output directory")
    parser.add_argument("--eval-only", type=str, help="Path to model to evaluate (skip training)")
    
    args = parser.parse_args()
    
    if args.eval_only:
        evaluate_trained_model(args.eval_only)
    else:
        model_path = train_deep_e_for_paper_replication(
            total_timesteps=args.timesteps,
            n_envs=args.envs,
            seed=args.seed,
            output_dir=args.output,
        )
        evaluate_trained_model(model_path)
