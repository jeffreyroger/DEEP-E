import { motion } from 'framer-motion'
import { ArrowRight, Activity, Thermometer, Shield } from 'lucide-react'
import { Link } from 'react-router-dom'
import CryoCore from '../components/CryoCore'
import HoloChip from '../components/HoloChip'
import ThermalShiftVisual from '../components/ThermalShiftVisual'
import NPUGraphVisual from '../components/NPUGraphVisual'

const Home = () => {
    return (
        <section className="container" style={{
            minHeight: '80vh',
            paddingTop: '60px',
            position: 'relative'
        }}>
            <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 0.8fr', gap: '40px', alignItems: 'center', width: '100%' }}>

                {/* Text Content */}
                <div>
                    <motion.div
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.6 }}
                    >
                        <span style={{
                            color: 'var(--color-primary)',
                            fontWeight: 600,
                            letterSpacing: '2px',
                            textTransform: 'uppercase',
                            fontSize: '0.9rem',
                            display: 'block',
                            marginBottom: '16px'
                        }}>
                            Hardware-Aware ABR Engine
                        </span>

                        {/* Title Animation Setup */}
                        <CryoCore />

                        <p style={{ fontSize: '1.2rem', color: 'var(--text-secondary)', marginBottom: '40px', maxWidth: '540px' }}>
                            The world's first ABR agent that reads your device's thermal velocity ($dT/dt$).
                            Prevent overheating before it happens.
                        </p>

                        <div style={{ display: 'flex', gap: '20px' }}>
                            <Link to="/benchmarks" style={{
                                background: 'var(--color-primary)',
                                color: 'var(--bg-deep)',
                                padding: '16px 32px',
                                borderRadius: '50px',
                                textDecoration: 'none',
                                fontWeight: 700,
                                display: 'inline-flex',
                                alignItems: 'center',
                                gap: '8px'
                            }}>
                                View Results <ArrowRight size={20} />
                            </Link>
                            <Link to="/technology" style={{
                                background: 'rgba(255,255,255,0.05)',
                                color: 'var(--text-primary)',
                                padding: '16px 32px',
                                borderRadius: '50px',
                                textDecoration: 'none',
                                fontWeight: 600,
                                border: '1px solid rgba(255,255,255,0.1)'
                            }}>
                                Technology
                            </Link>
                        </div>
                    </motion.div>

                    {/* Stats Preview */}
                    <motion.div
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ delay: 0.8, duration: 0.6 }}
                        style={{ display: 'flex', gap: '40px', marginTop: '80px', paddingTop: '40px', borderTop: '1px solid rgba(255,255,255,0.1)' }}
                    >
                        <div>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--text-muted)' }}>
                                <Thermometer size={16} /> Peak Temp
                            </div>
                            <div style={{ fontSize: '1.8rem', fontWeight: 700, color: 'var(--color-accent)' }}>51.8°C</div>
                        </div>
                        <div>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--text-muted)' }}>
                                <Activity size={16} /> Uptime
                            </div>
                            <div style={{ fontSize: '1.8rem', fontWeight: 700 }}>∞</div>
                        </div>
                    </motion.div>
                </div>

                {/* Visual Content (Right Side) */}
                <div style={{ position: 'relative', height: '500px' }}>
                    <div className="glass" style={{
                        width: '100%',
                        height: '100%',
                        position: 'relative',
                        overflow: 'hidden',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        background: 'linear-gradient(135deg, rgba(0, 240, 255, 0.05), rgba(112, 0, 255, 0.05))'
                    }}>
                        <div style={{ textAlign: 'center', width: '100%' }}>
                            <HoloChip />
                        </div>
                    </div>
                </div>
            </div>

            {/* Feature Highlights Grid */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '30px', marginTop: '100px', marginBottom: '140px' }}>
                {[
                    { icon: <Thermometer size={32} color="var(--color-danger)" />, title: "Predictive Control", desc: "Sees 5 seconds into the future to prevent thermal throttling before it triggers." },
                    { icon: <Activity size={32} color="var(--color-primary)" />, title: "Hardware Aware", desc: "Adapts policy based on device specific heat dissipation capacities." },
                    { icon: <Shield size={32} color="var(--color-accent)" />, title: "Zero Latency", desc: "Runs entirely on-device (NPU) with <5ms inference time." }
                ].map((feature, i) => (
                    <motion.div
                        key={i}
                        initial={{ opacity: 0, y: 20 }}
                        whileInView={{ opacity: 1, y: 0 }}
                        transition={{ delay: i * 0.2 }}
                        className="glass"
                        style={{ padding: '30px', borderRadius: '20px', background: 'rgba(255,255,255,0.02)' }}
                    >
                        <div style={{ marginBottom: '20px' }}>{feature.icon}</div>
                        <h3 style={{ fontSize: '1.4rem', marginBottom: '10px' }}>{feature.title}</h3>
                        <p style={{ color: 'var(--text-secondary)', lineHeight: 1.5 }}>{feature.desc}</p>
                    </motion.div>
                ))}
            </div>

            {/* Detailed Breakdown Section (The Paradigm Shift) */}
            <div style={{ marginTop: '0', paddingBottom: '100px' }}>
                <h2 style={{ fontSize: '3rem', textAlign: 'center', marginBottom: '80px' }}>The Paradigm Shift</h2>

                {/* Row 1 */}
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '80px', alignItems: 'center', marginBottom: '140px' }}>
                    <motion.div
                        initial={{ opacity: 0, x: -50 }}
                        whileInView={{ opacity: 1, x: 0 }}
                        transition={{ duration: 0.8 }}
                    >
                        <h3 style={{ fontSize: '2rem', marginBottom: '24px' }}>Stop Fighting the Heat. <br /> <span style={{ color: 'var(--color-primary)' }}>Manage It.</span></h3>
                        <p style={{ fontSize: '1.2rem', color: 'var(--text-secondary)', lineHeight: 1.6, marginBottom: '24px' }}>
                            Traditional streaming apps are "Thermal Blind". They download 4K video aggressively until the phone overheats, triggering a catastrophic OS throttle that kills playback.
                        </p>
                        <p style={{ fontSize: '1.2rem', color: 'var(--text-secondary)', lineHeight: 1.6 }}>
                            <strong>DEEP-E</strong> flips this script. By modeling the thermal capacity of the specific device (Smartphone vs Foldable), it "surfs" the thermal limit. It delivers the highest sustainable quality that <em>never</em> triggers a throttle. It's not just a player; it's a thermal control system.
                        </p>
                    </motion.div>

                    <motion.div
                        initial={{ opacity: 0, scale: 0.9 }}
                        whileInView={{ opacity: 1, scale: 1 }}
                        transition={{ duration: 0.8 }}
                        className="glass"
                        style={{ height: '400px', position: 'relative', overflow: 'hidden', background: 'var(--bg-panel)' }}
                    >
                        <ThermalShiftVisual />
                    </motion.div>
                </div>

                {/* Row 2: Hyper-Local Intelligence */}
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '80px', alignItems: 'center', marginBottom: '140px' }}>
                    <motion.div
                        initial={{ opacity: 0, scale: 0.9 }}
                        whileInView={{ opacity: 1, scale: 1 }}
                        transition={{ duration: 0.8 }}
                        className="glass"
                        style={{ height: '400px', background: 'rgba(112, 0, 255, 0.05)', position: 'relative', order: 2 }}
                    >
                        <NPUGraphVisual />
                    </motion.div>

                    <motion.div
                        initial={{ opacity: 0, x: 50 }}
                        whileInView={{ opacity: 1, x: 0 }}
                        transition={{ duration: 0.8 }}
                        style={{ order: 1 }}
                    >
                        <h3 style={{ fontSize: '2rem', marginBottom: '24px' }}>Hyper-Local Intelligence.</h3>
                        <p style={{ fontSize: '1.2rem', color: 'var(--text-secondary)', lineHeight: 1.6, marginBottom: '24px' }}>
                            Cloud solutions are too slow. DEEP-E runs entirely <strong>on-device</strong>.
                        </p>
                        <p style={{ fontSize: '1.2rem', color: 'var(--text-secondary)', lineHeight: 1.6 }}>
                            It samples sensors at 50ms intervals and infers outcomes using a custom quantized Neural Network (TFLite) running on the Neural Processing Unit. This means zero latency penalties and full privacy—your device data never leaves your hand.
                        </p>
                    </motion.div>
                </div>

                {/* Row 3: Sustainable Quality */}
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '80px', alignItems: 'center' }}>
                    <motion.div
                        initial={{ opacity: 0, x: -50 }}
                        whileInView={{ opacity: 1, x: 0 }}
                        transition={{ duration: 0.8 }}
                    >
                        <h3 style={{ fontSize: '2rem', marginBottom: '24px' }}>Sustainable Quality.</h3>
                        <p style={{ fontSize: '1.2rem', color: 'var(--text-secondary)', lineHeight: 1.6, marginBottom: '24px' }}>
                            Stability is the new speed.
                        </p>
                        <p style={{ fontSize: '1.2rem', color: 'var(--text-secondary)', lineHeight: 1.6 }}>
                            Users hate buffering and rapid quality drops. By managing heat, DEEP-E prevents the OS from panic-throttling the CPU. The result? A smooth, high-bitrate stream that lasts for hours, not minutes.
                        </p>
                    </motion.div>

                    <motion.div
                        initial={{ opacity: 0, scale: 0.9 }}
                        whileInView={{ opacity: 1, scale: 1 }}
                        transition={{ duration: 0.8 }}
                        className="glass"
                        style={{ height: '400px', background: 'rgba(0, 230, 118, 0.05)', position: 'relative' }}
                    >
                        <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', flexDirection: 'column' }}>
                            <div style={{ display: 'flex', gap: '10px', alignItems: 'flex-end', height: '100px', marginBottom: '20px' }}>
                                {[40, 60, 50, 70, 60, 80, 70, 90, 80, 90].map((h, i) => (
                                    <motion.div
                                        key={i}
                                        initial={{ height: 0 }}
                                        whileInView={{ height: h + '%' }}
                                        transition={{ duration: 0.5, delay: i * 0.1 }}
                                        style={{ width: '10px', background: 'var(--color-accent)', borderRadius: '2px' }}
                                    />
                                ))}
                            </div>
                            <p style={{ color: 'var(--color-accent)', fontWeight: 'bold' }}>Stable Bitrate</p>
                        </div>
                    </motion.div>
                </div>

            </div>
        </section>
    )
}

export default Home
