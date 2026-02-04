import { motion } from 'framer-motion'
import InteractiveThermalSim from '../components/InteractiveThermalSim'
import NeuralVisualizer from '../components/NeuralVisualizer'

// Simple animation variants
const fadeInUp = {
    hidden: { opacity: 0, y: 20 },
    visible: { opacity: 1, y: 0, transition: { duration: 0.6 } }
}

const Technology = () => {
    return (
        <div className="container" style={{ paddingBottom: '120px', paddingTop: '120px', minHeight: '100vh' }}>
            <motion.div
                initial="hidden"
                animate="visible"
                variants={fadeInUp}
                style={{ textAlign: 'center', marginBottom: '100px' }}
            >
                <h1 style={{ fontSize: '4rem', marginBottom: '30px' }}>Architecture Deep Dive</h1>
                <p style={{ fontSize: '1.4rem', color: 'var(--text-secondary)', maxWidth: '800px', margin: '0 auto' }}>
                    A hybrid control system fusing <strong>Probabilistic AI</strong> with <strong>Deterministic Physics</strong>.
                </p>
            </motion.div>

            {/* Section 1: Android Core */}
            <div style={{ marginBottom: '160px' }}>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '80px', alignItems: 'center' }}>
                    <motion.div initial="hidden" animate="visible" variants={fadeInUp}>
                        <h2 style={{ fontSize: '2.5rem', marginBottom: '20px', color: 'var(--color-primary)' }}>1. The Android Pulse</h2>
                        <h4 style={{ color: 'var(--text-muted)', marginBottom: '30px' }}>50ms Control Loop • Zero GC Allocations</h4>

                        <p style={{ color: 'var(--text-secondary)', marginBottom: '20px', fontSize: '1.1rem', lineHeight: 1.6 }}>
                            Standard Android apps are passive. DEEP-E is active. We injected a custom <code>TelemetryCollector</code> service directly into the application layer that polls the <code>HardwarePropertiesManager</code> via JNI.
                        </p>
                        <p style={{ color: 'var(--text-secondary)', marginBottom: '20px', fontSize: '1.1rem', lineHeight: 1.6 }}>
                            This unblocked sensor access allows us to see "Thermal Velocity" ($dT/dt$) in real-time, detecting heat spikes <em>seconds</em> before the OS throttles the CPU.
                        </p>
                    </motion.div>

                    <div className="glass" style={{ padding: '30px', borderRadius: '24px', background: 'rgba(0, 240, 255, 0.05)' }}>
                        <h4 style={{ marginBottom: '20px', borderBottom: '1px solid rgba(255,255,255,0.1)', paddingBottom: '10px' }}>Core Logic Loop (Kotlin)</h4>
                        <div style={{ fontFamily: 'monospace', fontSize: '0.9rem', color: 'var(--color-text)', lineHeight: 1.5 }}>
                            <div style={{ color: 'var(--color-primary)' }}>fun <span style={{ color: '#fff' }}>onHeartbeat</span>() {'{'}</div>
                            <div style={{ paddingLeft: '20px' }}>
                                <span style={{ color: '#888' }}>// 1. Read Hardware</span><br />
                                val t_skin = <span style={{ color: 'var(--color-accent)' }}>sensors.readSkinTemp()</span><br />
                                val v_batt = <span style={{ color: 'var(--color-accent)' }}>sensors.readVoltage()</span><br />
                                <br />
                                <span style={{ color: '#888' }}>// 2. Calculate Velocity</span><br />
                                val dt = (t_skin - last_t) / 0.05f<br />
                                <br />
                                <span style={{ color: '#888' }}>// 3. Inference</span><br />
                                val action = <span style={{ color: 'var(--color-secondary)' }}>brain.infer(t_skin, dt)</span>
                            </div>
                            <div>{'}'}</div>
                        </div>
                    </div>
                </div>
            </div>

            {/* Section 2: Neural Brain (Interactive) */}
            <div style={{ marginBottom: '160px' }}>
                <div style={{ textAlign: 'center', marginBottom: '60px' }}>
                    <h2 style={{ fontSize: '2.5rem', marginBottom: '10px', color: 'var(--color-secondary)' }}>2. The Neural Brain</h2>
                    <p style={{ color: 'var(--text-muted)' }}>Interactive Decision Map (Hover to Explore)</p>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1fr)', gap: '40px' }}>
                    <NeuralVisualizer />

                    <div style={{ textAlign: 'center', maxWidth: '700px', margin: '40px auto 0' }}>
                        <p style={{ color: 'var(--text-secondary)', fontSize: '1.1rem', lineHeight: 1.6 }}>
                            We replaced heuristic logic (BOLA) with a <strong>Pointwise GRU Agent</strong>. Unlike standard ABR algorithms that only look at <em>Network Speed</em>, our agent learns to balance the <em>Thermal Budget</em>.
                        </p>
                        <p style={{ color: 'var(--text-secondary)', fontSize: '1.1rem', lineHeight: 1.6, marginTop: '20px' }}>
                            It was trained using PPO (Proximal Policy Optimization) on a dataset of 5,000 thermal runoff events, teaching it to recognize the "heat signature" of a crash before it happens.
                        </p>
                    </div>
                </div>
            </div>

            {/* Section 3: Physics Safety (Interactive) */}
            <div>
                <div style={{ textAlign: 'center', marginBottom: '60px' }}>
                    <h2 style={{ fontSize: '2.5rem', marginBottom: '10px', color: 'var(--color-accent)' }}>3. Physics Safety Layer</h2>
                    <p style={{ color: 'var(--text-muted)' }}>Try the Simulator: See how DEEP-E handles High Power load.</p>
                </div>

                {/* Interactive Component */}
                <motion.div
                    initial={{ opacity: 0, y: 30 }}
                    whileInView={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.8 }}
                >
                    <InteractiveThermalSim />
                </motion.div>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '80px', marginTop: '80px', alignItems: 'center' }}>
                    <div>
                        <h3 style={{ fontSize: '1.8rem', marginBottom: '20px' }}>Why Simulation?</h3>
                        <p style={{ color: 'var(--text-secondary)', lineHeight: 1.6, marginBottom: '20px' }}>
                            Neural Networks are probabilistic—they can make mistakes. Physics is absolute.
                        </p>
                        <p style={{ color: 'var(--text-secondary)', lineHeight: 1.6 }}>
                            DEEP-E includes a <strong>Forward Simulator</strong> acting as a "Veto Guard". Before applying the AI's decision, it solves the RC Thermal Circuit equation 5 seconds into the future. If the projected temperature exceeds 57°C, the AI is overridden instantly.
                        </p>
                    </div>
                    <div className="glass" style={{ padding: '30px', borderRadius: '24px', background: 'rgba(0, 230, 118, 0.05)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                        <div style={{ fontSize: '2rem', fontFamily: 'serif', fontStyle: 'italic', color: 'var(--color-accent)' }}>
                            T<sub>next</sub> = T + (P - (T-T<sub>amb</sub>)/R) / C * dt
                        </div>
                    </div>
                </div>
            </div>

        </div>
    )
}

export default Technology
