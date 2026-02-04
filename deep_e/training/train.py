"""
Training module for Deep-E agent.

Implements PPO-based training loop for the Deep-E neural network.
Uses Stable Baselines3 for the core RL algorithm with custom
environment and callback integration.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional, Callable
import numpy as np
import json

try:
    import torch
    from stable_baselines3 import PPO
    from stable_baselines3.common.callbacks import BaseCallback, EvalCallback
    from stable_baselines3.common.vec_env import DummyVecEnv
    from stable_baselines3.common.torch_layers import BaseFeaturesExtractor
    import torch.nn as nn
    SB3_AVAILABLE = True
except ImportError:
    SB3_AVAILABLE = False
    # Create placeholder classes for when SB3 is not available
    class BaseCallback:
        def __init__(self, verbose=0): pass
    class BaseFeaturesExtractor:
        def __init__(self, observation_space, features_dim): pass
    class nn:
        class Module: pass
        class Sequential: pass
        class Linear: pass
        class ReLU: pass
        class GRU: pass

from deep_e.config import Config, get_config
from deep_e.envs.abr_env import ABREnv


@dataclass
class TrainingConfig:
    """Training hyperparameters."""
    # PPO parameters
    learning_rate: float = 3e-4
    gamma: float = 0.99
    gae_lambda: float = 0.95
    clip_range: float = 0.2
    ent_coef: float = 0.01
    vf_coef: float = 0.5
    max_grad_norm: float = 0.5
    
    # Training schedule
    total_timesteps: int = 100_000
    n_steps: int = 2048
    batch_size: int = 64
    n_epochs: int = 10
    
    # Architecture
    hidden_size: int = 128
    
    # Logging
    log_interval: int = 10
    eval_episodes: int = 10
    eval_freq: int = 10_000
    
    # Output
    save_path: str = "results/models"


class ThermalLoggingCallback(BaseCallback):
    """
    Callback for logging thermal-specific metrics during training.
    
    Tracks:
    - Mean temperature during episodes
    - Heating Wall violations (T > 60°C)
    - Survival time
    - Quality vs thermal trade-off
    """
    
    def __init__(self, verbose: int = 0):
        super().__init__(verbose)
        self.episode_rewards = []
        self.episode_temps = []
        self.episode_survivals = []
        self.heating_wall_violations = []
        
    def _on_step(self) -> bool:
        # Get info from current step
        infos = self.locals.get("infos", [])
        
        for info in infos:
            if "episode" in info:
                # Episode finished
                self.episode_rewards.append(info["episode"]["r"])
                
            if "temperature" in info:
                self.episode_temps.append(info["temperature"])
                
            if "thermal_class" in info:
                if info["thermal_class"] in ["critical", "shutdown"]:
                    self.heating_wall_violations.append(1)
                else:
                    self.heating_wall_violations.append(0)
        
        return True
    
    def _on_rollout_end(self) -> None:
        if self.episode_temps:
            mean_temp = np.mean(self.episode_temps)
            self.logger.record("thermal/mean_temperature", mean_temp)
            
        if self.heating_wall_violations:
            wall_rate = np.mean(self.heating_wall_violations)
            self.logger.record("thermal/heating_wall_rate", wall_rate)
        
        # Reset for next rollout
        self.episode_temps = []
        self.heating_wall_violations = []


class GRUExtractor(BaseFeaturesExtractor):
    """
    Custom feature extractor using GRU for temporal modeling.
    
    Implements the Pointwise GRU architecture from the paper.
    """
    
    def __init__(
        self,
        observation_space,
        features_dim: int = 128,
    ):
        super().__init__(observation_space, features_dim)
        
        obs_dim = observation_space.shape[0]
        
        self.input_embed = nn.Sequential(
            nn.Linear(obs_dim, features_dim),
            nn.ReLU(),
        )
        
        self.gru = nn.GRU(
            input_size=features_dim,
            hidden_size=features_dim,
            num_layers=1,
            batch_first=True,
        )
        
        self.hidden = None
    
    def forward(self, observations):
        x = self.input_embed(observations)
        
        # GRU expects 3D input
        if x.dim() == 2:
            x = x.unsqueeze(1)
        
        # Handle hidden state for batched environments
        batch_size = x.shape[0]
        if self.hidden is None or self.hidden.shape[1] != batch_size:
            self.hidden = torch.zeros(1, batch_size, x.shape[-1], device=x.device)
        
        gru_out, self.hidden = self.gru(x, self.hidden.detach())
        
        return gru_out.squeeze(1)


def create_env(
    config: Optional[Config] = None,
    seed: Optional[int] = None,
) -> ABREnv:
    """Create ABR environment instance."""
    return ABREnv(config=config, seed=seed)


def train_deep_e(
    config: Optional[Config] = None,
    training_config: Optional[TrainingConfig] = None,
    device_type: str = "smartphone",
    seed: int = 42,
    verbose: int = 1,
    use_thermal_echo: bool = False,
) -> Dict[str, Any]:
    """
    Train Deep-E agent using PPO.
    
    Args:
        config: Deep-E framework configuration
        training_config: Training hyperparameters
        device_type: Target device type for ATS
        seed: Random seed
        verbose: Logging verbosity
        
    Returns:
        Dictionary with training results and model path
    """
    if not SB3_AVAILABLE:
        print("Warning: stable-baselines3 not available. Using heuristic agent.")
        return {"status": "skipped", "reason": "sb3_not_available"}
    
    # Setup
    config = config or get_config(device_type)
    training_config = training_config or TrainingConfig()
    
    save_path = Path(training_config.save_path)
    save_path.mkdir(parents=True, exist_ok=True)
    
    # Create environment
    def make_env():
        env = create_env(config=config, seed=seed)
        if use_thermal_echo:
            from deep_e.training.wrappers import ThermalEchoWrapper
            bitrates = config.network.bitrates
            env = ThermalEchoWrapper(env, bitrates, device_model=device_type)
        return env
    
    env = DummyVecEnv([make_env])
    
    # Create evaluation environment
    def make_eval_env():
        env = create_env(config=config, seed=seed + 100)
        if use_thermal_echo:
            from deep_e.training.wrappers import ThermalEchoWrapper
            bitrates = config.network.bitrates
            env = ThermalEchoWrapper(env, bitrates, device_model=device_type)
        return env

    eval_env = DummyVecEnv([make_eval_env])
    
    # Configure policy
    policy_kwargs = {
        "net_arch": dict(pi=[training_config.hidden_size], vf=[training_config.hidden_size]),
        # Optionally use custom GRU extractor
        # "features_extractor_class": GRUExtractor,
        # "features_extractor_kwargs": {"features_dim": training_config.hidden_size},
    }
    
    # Create PPO agent
    model = PPO(
        "MlpPolicy",
        env,
        learning_rate=training_config.learning_rate,
        n_steps=training_config.n_steps,
        batch_size=training_config.batch_size,
        n_epochs=training_config.n_epochs,
        gamma=training_config.gamma,
        gae_lambda=training_config.gae_lambda,
        clip_range=training_config.clip_range,
        ent_coef=training_config.ent_coef,
        vf_coef=training_config.vf_coef,
        max_grad_norm=training_config.max_grad_norm,
        policy_kwargs=policy_kwargs,
        verbose=verbose,
        seed=seed,
    )
    
    # Setup callbacks
    thermal_callback = ThermalLoggingCallback(verbose=verbose)
    eval_callback = EvalCallback(
        eval_env,
        best_model_save_path=str(save_path / "best"),
        log_path=str(save_path / "logs"),
        eval_freq=training_config.eval_freq,
        n_eval_episodes=training_config.eval_episodes,
        deterministic=True,
        render=False,
    )
    
    # Train
    print(f"Training Deep-E for {training_config.total_timesteps} timesteps...")
    model.learn(
        total_timesteps=training_config.total_timesteps,
        callback=[thermal_callback, eval_callback],
        progress_bar=True,
    )
    
    # Save final model
    model_path = save_path / "deep_e_final"
    model.save(str(model_path))
    print(f"Model saved to {model_path}")
    
    # Save training config
    config_path = save_path / "training_config.json"
    with open(config_path, "w") as f:
        json.dump({
            "device_type": device_type,
            "total_timesteps": training_config.total_timesteps,
            "learning_rate": training_config.learning_rate,
            "hidden_size": training_config.hidden_size,
        }, f, indent=2)
    
    # Cleanup
    env.close()
    eval_env.close()
    
    return {
        "status": "success",
        "model_path": str(model_path),
        "config_path": str(config_path),
    }


def load_trained_agent(
    model_path: str,
    config: Optional[Config] = None,
):
    """Load a trained Deep-E agent."""
    if not SB3_AVAILABLE:
        raise ImportError("stable-baselines3 required to load trained agent")
    
    return PPO.load(model_path)

