# Deep-E: Thermal-Aware ABR Streaming Framework
## Comprehensive Technical Report

This document provides a detailed overview of the Deep-E (ForestABR) project, covering its mathematical foundations, software architecture, reinforcement learning models, and core features.

---

## 1. Project Overview & The "Mobile Multimedia Paradox"

The Deep-E project addresses the **Mobile Multimedia Paradox**: while modern 5G networks and mobile SoCs can support 4K/8K video streaming, the device's passive cooling cannot sustain the resulting thermal load. Standard ABR algorithms (BOLA, Pensieve) ignore device physics, leading to **Thermal Runaway** and system throttling.

Deep-E bridges the gap between network Quality of Experience (QoE) and device thermodynamics by incorporating hardware-aware telemetry into the ABR control loop.

### Key Goals:
- Extend video playback duration in thermally constrained environments.
- Maintain a stable operating temperature below the "Heating Wall."
- Adaptively scale performance across different mobile form factors (Smartphones, Tablets, Foldables).

---

## 2. Mathematical Foundations

### 2.1 Thermal RC Model
Deep-E models device thermodynamics using an electrical analogy (Resistance-Capacitance):

$$T(t+1) = T(t) + \frac{(P_{total} \cdot R_{th} - (T(t) - T_{ambient})) \cdot \Delta t}{\tau}$$

- **$R_{th}$ (Thermal Resistance):** Difficulty of heat rejection (K/W).
- **$C_{th}$ (Thermal Capacitance):** Heat storage capacity (J/K).
- **$\tau = R_{th} \cdot C_{th}$:** Thermal time constant.
- **$P_{total}$:** Total power dissipation (W).

### 2.2 Power Consumption Model
The total power is the sum of decoder, radio, and leakage components:

$$P_{total} = P_{baseline} + P_{dec} + P_{radio} + P_{leak}$$

1.  **Decoder Power ($P_{dec}$):** $k_{dec} \cdot \text{bitrate}^{\alpha}$ (Superlinear scaling).
2.  **Radio Power ($P_{radio}$):** High in active 5G states (~3.0W during download).
3.  **Leakage Power ($P_{leak}$):** **The Heating Wall** effect.
    $$P_{leak} = P_{base\_leak} \cdot e^{\frac{T - T_{wall}}{T_{scale}}}$$
    Leakage surges exponentially above $60^\circ C$, creating a critical efficiency boundary.

### 2.3 Reward Function
The agent optimizes a multi-objective reward:

$$R = \text{Quality} - \lambda \cdot \text{Rebuffer} - \text{Smoothness} - \mu(E) \cdot \sigma \cdot P_{total} - \text{WallPenalty}$$

- **Quality:** $\log(\text{bitrate} + 1)$.
- **Rebuffer:** Heavy penalty for stalls ($\approx 4.3 \times \text{time}$).
- **Power Penalty:** Scaled by battery state ($\mu(E)$) and device form factor ($\sigma$).
- **Wall Penalty:** Significant penalty for exceeding $60^\circ C$.

---

## 3. Core Innovations

### 3.1 Augmented State Space ($S_{Deep-E}$)
Unlike traditional agents, Deep-E observes physical telemetry:
- **Throughput History:** Recent network capacity.
- **Buffer Level:** Current playback safety margin.
- **Decoding Time ($\tau_{dec}$):** Proxy for CPU strain and codec complexity.
- **Thermal Derivative ($dT/dt$):** **The Early Warning Signal.**
- **Battery SoC:** modulates power preservation aggressiveness.
- **Normalized Temperature:** Current thermal state.

### 3.2 Anticipatory Control
By monitoring $dT/dt$, Deep-E can detect a rapid heating trend *before* the device hits critical limits. This allows the agent to downshift bitrates proactively, flattening the thermal curve and avoiding the Heating Wall entirely.

### 3.3 Adaptive Thermal Scaling (ATS)
Deep-E generalizes across devices by adjusting its power penalty using a device-specific scalar $\sigma$:
| Device Type | $\sigma$ (Scaling) | Logic |
| :--- | :--- | :--- |
| Smartphone | 1.0 | Baseline benchmark. |
| Tablet | 0.6 | Relaxed; high mass allows more power. |
| Foldable (Folded) | 1.2 | Aggressive; high resistance/low surface area. |

---

## 4. Software Architecture

The codebase is organized into modular components:

### 4.1 Environment: `ABREnv` (deep_e/envs/abr_env.py)
A Gymnasium-compatible environment that integrates:
- **Network Simulation:** Fjord5G-inspired trace processing.
- **Physical Simulation:** Real-time updates to thermal and battery states.
- **Reward Calculation:** Implementation of the hardware-aware multi-objective utility.

### 4.2 Agents: `DeepEAgent` (deep_e/agents/deep_e_agent.py)
The core neural agent:
- **Architecture:** Pointwise GRU with 128 hidden units.
- **Optimization:** Proximal Policy Optimization (PPO).
- **Inference:** Optimized for mobile NPUs/CPUs (Pointwise operations/ARM NEON).

### 4.3 Simulation Models:
- **`ThermalModel` (deep_e/thermal_model.py):** Implements the validated RC equations and derivative smoothing.
- **`PowerModel` (deep_e/power_model.py):** Calculates sub-component power draw (Decoder, 5G Radio, Leakage).

---

## 5. Performance Results

In comparative evaluations against BOLA and Pensieve:
- **Session Survival:** Deep-E extended playback by **~107%**.
- **Thermal Stability:** Maintained a mean temperature of **50.7°C**, compared to the **70°C+** runaway seen in baseline algorithms.
- **QoE Trade-off:** Successfully traded marginal video quality for system availability, ensuring the video remains watchable for the entire session.

---

## 6. Project Directory Structure

```text
ForestABR/
├── main.py                    # CLI entry point (train, evaluate, dashboard)
├── deep_e/
│   ├── agents/
│   │   ├── deep_e_agent.py    # Main neural agent (Pointwise GRU)
│   │   ├── bola.py            # Baseline BOLA
│   │   └── pensieve.py        # Baseline Pensieve
│   ├── envs/
│   │   └── abr_env.py         # Gymnasium environment
│   ├── thermal_model.py       # RC thermal simulation logic
│   ├── power_model.py         # Power consumption calculations
│   └── config.py              # Validated parameters (Rth, Cth, sigma)
└── results/                   # Training/Evaluation data
```

---

## 7. Key Code Snippet: Anticipatory Logic

```python
# From deep_e/agents/deep_e_agent.py

# KEY INSIGHT: Derivative-based anticipation
if dT_dt > self.dT_dt_critical:
    thermal_factor *= 0.5  # Rapid heating: aggressive throttle
elif dT_dt > self.dT_dt_warning:
    thermal_factor *= 0.7  # Moderate heating: cautious

# Combine network-optimal action with thermal constraints
action = min(base_network_action, max_action_allowed_by_thermals)
```

---

*This report summarizes the collective work on the ForestABR framework, demonstrating a robust, physically grounded approach to mobile video streaming.*
