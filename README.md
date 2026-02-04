# Deep-E: Hardware-Aware ABR Streaming Framework

A reinforcement learning framework for thermal-aware Adaptive Bitrate (ABR) streaming on mobile devices.

## Overview

Deep-E bridges the gap between network-layer QoE optimization and device physics by incorporating thermal telemetry into ABR decision-making. The framework demonstrates that thermally-aware agents can extend mobile video playback by ~107% compared to traditional approaches.

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Training
```bash
python main.py train --device smartphone --episodes 1000
```

### Evaluation
```bash
python main.py evaluate --agents deep_e,bola,pensieve --episodes 100
```

### Visualization
```bash
python main.py dashboard --results results/
```

## Project Structure

```
ForestABR/
├── main.py                    # CLI entry point
├── requirements.txt
├── deep_e/
│   ├── config.py              # Centralized configuration
│   ├── thermal_model.py       # RC thermal simulation
│   ├── power_model.py         # Power consumption models
│   ├── network_simulator.py   # Network trace simulation
│   ├── envs/
│   │   └── abr_env.py         # Gymnasium environment
│   ├── agents/
│   │   ├── bola.py            # BOLA baseline
│   │   ├── pensieve.py        # Pensieve baseline
│   │   └── deep_e_agent.py    # Deep-E neural agent
│   ├── training/
│   │   ├── train.py           # PPO training
│   │   └── evaluate.py        # Metrics & comparison
│   └── visualization/
│       └── dashboard.py       # Matplotlib plots
└── results/                   # Training outputs
```

## Key Concepts

- **Heating Wall**: Exponential leakage power surge above 60°C
- **Anticipatory Control**: Using dT/dt to predict thermal trends
- **Adaptive Thermal Scaling**: Form factor-aware penalty adjustment

## References

Based on "Deep-E: Cyber-Physical Resilience in Mobile ABR Streaming"
