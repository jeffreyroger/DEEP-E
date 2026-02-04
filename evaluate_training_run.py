import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
from pathlib import Path
import json
from deep_e.training.train import load_trained_agent
from deep_e.config import get_config
from deep_e.training.wrappers import ThermalEchoWrapper
from deep_e.envs.abr_env import ABREnv
from deep_e.agents.thermal_echo_agent import ThermalEchoAgent

def evaluate_run():
    print("Loading training logs...")
    log_dir = Path("results/models/logs")
    
    # 1. Analyze Training Progress (evaluations.npz from EvalCallback)
    eval_file = log_dir / "evaluations.npz"
    if eval_file.exists():
        data = np.load(eval_file)
        timesteps = data['timesteps']
        results = data['results']
        ep_lengths = data['ep_lengths']
        
        # Mean reward
        mean_rewards = np.mean(results, axis=1)
        std_rewards = np.std(results, axis=1)
        
        # Plot Learning Curve
        plt.figure(figsize=(10, 6))
        plt.plot(timesteps, mean_rewards, label='Mean Reward')
        plt.fill_between(timesteps, mean_rewards - std_rewards, mean_rewards + std_rewards, alpha=0.2)
        plt.title('Deep-E Training Progress (with ThermalEcho Wrapper)')
        plt.xlabel('Timesteps')
        plt.ylabel('Reward')
        plt.grid(True, alpha=0.3)
        plt.legend()
        plt.savefig("results/plots/training_reward_curve.png")
        plt.close()
        print("Generated reward curve.")
        
        # Plot Survival Time (Approximated by ep_lengths)
        # In sim, 1 step = 2 seconds usually (chunk duration)
        # So survival ~ steps * 2 (roughly)
        mean_steps = np.mean(ep_lengths, axis=1)
        plt.figure(figsize=(10, 6))
        plt.plot(timesteps, mean_steps, color='green')
        plt.title('Agent Survival Progress')
        plt.xlabel('Timesteps')
        plt.ylabel('Episode Steps (Survival)')
        plt.grid(True, alpha=0.3)
        plt.savefig("results/plots/training_survival_curve.png")
        plt.close()

    # 2. Evaluate Final Model
    print("Evaluating Final Model...")
    model_path = "results/models/deep_e_final"
    try:
        model = load_trained_agent(model_path)
    except:
        print("Could not load PPO model. Falling back to heuristic check or skipping.")
        return

    config = get_config("smartphone")
    bitrates = config.network.bitrates
    
    # Create Env with Wrapper (Simulating the constrained training)
    def make_env():
        env = ABREnv(config=config, seed=12345)
        return ThermalEchoWrapper(env, bitrates, device_model="smartphone")
        
    env = make_env()
    
    episodes = 5
    metrics = {
        "survival_time": [],
        "max_temp": [],
        "mean_quality": [],
        "rebuffer": [],
        "actions": []
    }
    
    print(f"Running {episodes} episodes...")
    for i in range(episodes):
        obs, info = env.reset()
        done = False
        total_reward = 0
        
        # For plotting trajectory of last episode
        temps = []
        bitrates_log = []
        
        while not done:
            action, _ = model.predict(obs, deterministic=True)
            obs, reward, terminated, truncated, info = env.step(action)
            done = terminated or truncated
            total_reward += reward
            
            temps.append(info.get("temperature", 30.0))
            # action here is the ENFORCED action (returned by wrapper's step?) 
            # Wait, wrapper environment 'step' takes action and returns obs/reward.
            # The info dict might contain 'original_action' if we logged it, but wrapper obscures it.
            # However, the action passed to 'step' in the wrapper logic IS the output of the wrapper? 
            # No, 'env.step(action)' in client code calls 'wrapper.step(action)'. 'wrapper' takes 'action', enforces it, calls 'inner.step(enforced)'.
            # So we don't know the Enforced action unless we inspect 'env' or 'info'.
            # Deep-E env usually tracks quality in history.
            
        m = env.env.get_metrics() # Unwrap to ABREnv to get metrics
        metrics["survival_time"].append(m["survival_time_s"])
        metrics["max_temp"].append(m["max_temperature"])
        metrics["mean_quality"].append(m["mean_quality_mbps"])
        metrics["rebuffer"].append(m["total_rebuffer_s"])
        
        # Plot last episode trajectory
        if i == episodes - 1:
            plt.figure(figsize=(10, 6))
            time_axis = np.arange(len(temps)) * 2.0 # approx 2s chunks
            plt.plot(time_axis, temps, label='Temperature (°C)', color='red')
            plt.axhline(y=60, color='black', linestyle='--', label='Heating Wall (60°C)')
            plt.axhline(y=57, color='orange', linestyle=':', label='Echo Veto (57°C)')
            plt.title('Final Trained Model - Thermal Trajectory')
            plt.xlabel('Time (s)')
            plt.ylabel('Temperature (°C)')
            plt.legend()
            plt.grid(True)
            plt.savefig("results/plots/final_model_thermal_traj.png")
            plt.close()

    # Summary
    summary = {
        "mean_survival": float(np.mean(metrics["survival_time"])),
        "mean_max_temp": float(np.mean(metrics["max_temp"])),
        "mean_quality": float(np.mean(metrics["mean_quality"])),
        "shutdown_rate": float(np.mean([1 if s < 1000 else 0 for s in metrics["survival_time"]])) # approx check
    }
    
    with open("results/training_detailed_eval.json", "w") as f:
        json.dump(summary, f, indent=2)
        
    print("Evaluation Complete.")
    print(summary)

if __name__ == "__main__":
    evaluate_run()
