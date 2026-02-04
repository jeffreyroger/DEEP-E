import { motion } from 'framer-motion'
import { Cpu, Zap, Radio, Activity } from 'lucide-react'

const HoloChip = () => {
    return (
        <div style={{ position: 'relative', width: '280px', height: '280px', margin: '0 auto 30px' }}>
            {/* Holographic Base Plate */}
            <motion.div
                animate={{ rotateX: [10, 20, 10], rotateY: [0, 10, 0] }}
                transition={{ duration: 6, repeat: Infinity, ease: "easeInOut" }}
                style={{
                    width: '100%', height: '100%',
                    background: 'rgba(0, 10, 30, 0.6)',
                    borderRadius: '24px',
                    border: '1px solid rgba(0, 240, 255, 0.3)',
                    boxShadow: '0 0 30px rgba(0, 240, 255, 0.1), inset 0 0 20px rgba(0, 240, 255, 0.05)',
                    display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center',
                    position: 'relative',
                    backdropFilter: 'blur(10px)',
                    transformStyle: 'preserve-3d'
                }}
            >
                {/* Circuit Traces Background */}
                <svg style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', opacity: 0.2 }}>
                    <pattern id="circuit" x="0" y="0" width="40" height="40" patternUnits="userSpaceOnUse">
                        <path d="M10 10 L30 10 L30 30 M10 30 L10 10" stroke="var(--color-primary)" fill="none" strokeWidth="1" />
                        <circle cx="30" cy="30" r="2" fill="var(--color-primary)" />
                    </pattern>
                    <rect width="100%" height="100%" fill="url(#circuit)" />
                </svg>

                {/* Central CPU Core */}
                <div style={{ position: 'relative', zIndex: 10 }}>
                    <motion.div
                        animate={{ boxShadow: ['0 0 10px var(--color-primary)', '0 0 40px var(--color-primary)', '0 0 10px var(--color-primary)'] }}
                        transition={{ duration: 2, repeat: Infinity }}
                        style={{
                            width: '80px', height: '80px',
                            background: 'linear-gradient(135deg, #1a237e, #000)',
                            borderRadius: '16px',
                            display: 'flex', alignItems: 'center', justifyContent: 'center',
                            border: '2px solid var(--color-primary)'
                        }}
                    >
                        <Cpu size={40} color="var(--color-primary)" />
                    </motion.div>
                </div>

                {/* Floating Data Nodes */}
                <div style={{ position: 'absolute', width: '100%', height: '100%' }}>
                    {[
                        { icon: <Zap size={14} />, label: "PWR", x: 20, y: 30, delay: 0 },
                        { icon: <Radio size={14} />, label: "NET", x: 80, y: 20, delay: 1 },
                        { icon: <Activity size={14} />, label: "TMP", x: 20, y: 70, delay: 2 },
                        { icon: <Cpu size={14} />, label: "NPU", x: 80, y: 80, delay: 1.5 },
                    ].map((node, i) => (
                        <motion.div
                            key={i}
                            animate={{ y: [0, -5, 0], opacity: [0.7, 1, 0.7] }}
                            transition={{ duration: 3, delay: node.delay, repeat: Infinity }}
                            style={{
                                position: 'absolute',
                                left: `${node.x}%`, top: `${node.y}%`,
                                padding: '6px 12px',
                                background: 'rgba(0, 240, 255, 0.1)',
                                border: '1px solid var(--color-primary)',
                                borderRadius: '8px',
                                fontSize: '0.7rem',
                                color: 'var(--color-primary)',
                                display: 'flex', alignItems: 'center', gap: '6px'
                            }}
                        >
                            {node.icon} {node.label}
                        </motion.div>
                    ))}
                </div>

                {/* Scanning Laser Effect */}
                <motion.div
                    animate={{ top: ['0%', '100%', '0%'] }}
                    transition={{ duration: 4, repeat: Infinity, ease: "linear" }}
                    style={{
                        position: 'absolute', left: 0, right: 0, height: '2px',
                        background: 'linear-gradient(90deg, transparent, var(--color-accent), transparent)',
                        opacity: 0.8,
                        boxShadow: '0 0 10px var(--color-accent)'
                    }}
                />
            </motion.div>

            {/* Status Text Below */}
            <div style={{ textAlign: 'center', marginTop: '20px' }}>
                <h3 style={{ margin: '0 0 5px 0', fontSize: '1.5rem', color: '#fff' }}>DEEP-E Core</h3>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px' }}>
                    <span style={{ width: '8px', height: '8px', background: 'var(--color-accent)', borderRadius: '50%', boxShadow: '0 0 5px var(--color-accent)' }}></span>
                    <span style={{ color: 'var(--color-accent)', fontSize: '0.9rem', fontWeight: 'bold' }}>SYSTEM ACTIVE</span>
                </div>
            </div>
        </div>
    )
}

export default HoloChip
