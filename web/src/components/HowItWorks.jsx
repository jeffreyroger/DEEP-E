import { motion } from 'framer-motion'
import { Thermometer, Brain, ShieldAlert, PlayCircle } from 'lucide-react'

const steps = [
    {
        icon: <Thermometer size={32} color="var(--color-primary)" />,
        title: "1. Telemetry",
        desc: "We sample temperature velocity (dT/dt) every 50ms to detect heating trends before they happen."
    },
    {
        icon: <Brain size={32} color="var(--color-secondary)" />,
        title: "2. Neural Decision",
        desc: "Deep-E proposes the optimal bitrate for network throughput using a Pointwise GRU."
    },
    {
        icon: <ShieldAlert size={32} color="var(--color-danger)" />,
        title: "3. Safety Veto",
        desc: "ThermalEcho simulates 5s into the future. If projected temp > 57°C, the request is hard-vetoed.",
        highlight: true
    },
    {
        icon: <PlayCircle size={32} color="var(--color-accent)" />,
        title: "4. Execution",
        desc: "The safe chunk is downloaded. Zero thermal shutdowns, maximimum possible quality."
    }
]

const HowItWorks = () => {
    return (
        <section id="how" className="container" style={{ padding: '100px 24px' }}>
            <div style={{ textAlign: 'center', marginBottom: '60px' }}>
                <span style={{ color: 'var(--color-secondary)', fontWeight: 600, letterSpacing: '1px' }}>THE ARCHITECTURE</span>
                <h2 style={{ fontSize: '2.5rem' }}>Decision Fusion Engine</h2>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '24px' }}>
                {steps.map((step, i) => (
                    <motion.div
                        key={i}
                        initial={{ opacity: 0, y: 20 }}
                        whileInView={{ opacity: 1, y: 0 }}
                        viewport={{ once: true }}
                        transition={{ delay: i * 0.1 }}
                        className={`glass ${step.highlight ? 'glow-border' : ''}`}
                        style={{ padding: '32px', position: 'relative', overflow: 'hidden' }}
                    >
                        {step.highlight && (
                            <div style={{
                                position: 'absolute', top: 0, left: 0, width: '4px', height: '100%',
                                background: 'var(--color-danger)', boxShadow: '0 0 10px var(--color-danger)'
                            }} />
                        )}
                        <div style={{ marginBottom: '20px', background: 'rgba(255,255,255,0.05)', width: '64px', height: '64px', borderRadius: '12px', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                            {step.icon}
                        </div>
                        <h3 style={{ marginBottom: '12px', fontSize: '1.2rem' }}>{step.title}</h3>
                        <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>{step.desc}</p>
                    </motion.div>
                ))}
            </div>
        </section>
    )
}

export default HowItWorks
