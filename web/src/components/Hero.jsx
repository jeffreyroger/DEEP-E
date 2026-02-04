import { motion } from 'framer-motion'
import { ArrowRight, Activity, Thermometer, Shield } from 'lucide-react'

const Hero = () => {
    return (
        <section style={{
            minHeight: '100vh',
            display: 'flex',
            alignItems: 'center',
            paddingTop: '80px',
            position: 'relative'
        }}>
            <div className="container" style={{ display: 'grid', gridTemplateColumns: '1.2fr 0.8fr', gap: '40px', alignItems: 'center' }}>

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
                        <h1 className="glow-text" style={{ fontSize: '3.5rem', marginBottom: '24px', lineHeight: 1.1 }}>
                            Stream Infinite. <br />
                            <span className="text-gradient">Stay Cool.</span>
                        </h1>
                        <p style={{ fontSize: '1.2rem', color: 'var(--text-secondary)', marginBottom: '40px', maxWidth: '540px' }}>
                            The first reinforcement learning agent that reads your device's thermal velocity ($dT/dt$). Zero shutdowns, 100% infinite playback.
                        </p>

                        <div style={{ display: 'flex', gap: '20px' }}>
                            <a href="#dashboard" style={{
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
                                View Benchmarks <ArrowRight size={20} />
                            </a>
                            <a href="#how" style={{
                                background: 'rgba(255,255,255,0.05)',
                                color: 'var(--text-primary)',
                                padding: '16px 32px',
                                borderRadius: '50px',
                                textDecoration: 'none',
                                fontWeight: 600,
                                border: '1px solid rgba(255,255,255,0.1)'
                            }}>
                                How it Works
                            </a>
                        </div>
                    </motion.div>

                    {/* Stats */}
                    <motion.div
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ delay: 0.4, duration: 0.6 }}
                        style={{ display: 'flex', gap: '40px', marginTop: '80px' }}
                    >
                        <div>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--text-muted)' }}>
                                <Thermometer size={16} /> Max Temp
                            </div>
                            <div style={{ fontSize: '1.8rem', fontWeight: 700, color: 'var(--color-accent)' }}>51.8°C</div>
                        </div>
                        <div>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--text-muted)' }}>
                                <Activity size={16} /> Survival
                            </div>
                            <div style={{ fontSize: '1.8rem', fontWeight: 700 }}>Infinite</div>
                        </div>
                        <div>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--text-muted)' }}>
                                <Shield size={16} /> Shutdowns
                            </div>
                            <div style={{ fontSize: '1.8rem', fontWeight: 700, color: 'var(--color-primary)' }}>0.0%</div>
                        </div>
                    </motion.div>
                </div>

                {/* Visual Content (Abstract Representation) */}
                <div style={{ position: 'relative', height: '500px' }}>
                    <div className="glass" style={{
                        width: '100%',
                        height: '100%',
                        position: 'relative',
                        overflow: 'hidden',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center'
                    }}>
                        <div style={{ textAlign: 'center' }}>
                            {/* Animated Pulse */}
                            <motion.div
                                animate={{ scale: [1, 1.1, 1], opacity: [0.5, 0.8, 0.5] }}
                                transition={{ repeat: Infinity, duration: 4 }}
                                style={{
                                    width: '200px',
                                    height: '200px',
                                    borderRadius: '50%',
                                    background: 'radial-gradient(circle, var(--color-primary) 0%, transparent 70%)',
                                    margin: '0 auto',
                                    filter: 'blur(40px)'
                                }}
                            />
                            <h3 style={{ position: 'relative', zIndex: 10 }}>ThermalEcho Active</h3>
                            <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>Real-time Inference</p>
                        </div>
                    </div>
                </div>
            </div>
        </section>
    )
}

export default Hero
