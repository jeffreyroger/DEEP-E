import { motion } from 'framer-motion'
import { useState } from 'react'
import { Brain, Wifi, Battery, Clock } from 'lucide-react'

const NeuralVisualizer = () => {
    const [hoveredNode, setHoveredNode] = useState(null)

    const inputs = [
        { id: 'throughput', icon: <Wifi size={18} />, label: 'Throughput', desc: 'Avg: 25 Mbps' },
        { id: 'buffer', icon: <Clock size={18} />, label: 'Buffer Level', desc: '14.2 seconds' },
        { id: 'thermal', icon: <Battery size={18} />, label: 'Thermal Vel', desc: '+0.05 °C/s' }
    ]

    const outputs = [
        { id: 'bitrate', label: 'Select Bitrate', desc: '1080p (4500 kbps)' }
    ]

    return (
        <div className="glass" style={{ padding: '40px', borderRadius: '24px', position: 'relative', overflow: 'hidden' }}>
            <h3 style={{ textAlign: 'center', marginBottom: '40px', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '10px' }}>
                <Brain color="var(--color-secondary)" /> Neural Decision Map
            </h3>

            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', position: 'relative', zIndex: 2 }}>

                {/* Input Layer */}
                <div style={{ display: 'flex', flexDirection: 'column', gap: '30px' }}>
                    {inputs.map((input, i) => (
                        <motion.div
                            key={input.id}
                            onHoverStart={() => setHoveredNode(input.id)}
                            onHoverEnd={() => setHoveredNode(null)}
                            whileHover={{ scale: 1.05 }}
                            style={{
                                padding: '10px 20px',
                                background: 'rgba(255,255,255,0.05)',
                                borderRadius: '12px',
                                border: hoveredNode === input.id ? '1px solid var(--color-primary)' : '1px solid transparent',
                                cursor: 'crosshair',
                                display: 'flex',
                                alignItems: 'center',
                                gap: '10px',
                                width: '180px'
                            }}
                        >
                            <div style={{ color: 'var(--color-secondary)' }}>{input.icon}</div>
                            <div>
                                <div style={{ fontSize: '0.9rem', fontWeight: 'bold' }}>{input.label}</div>
                                <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>{input.desc}</div>
                            </div>
                            {/* Connector Line Start */}
                            <div style={{ position: 'absolute', right: '-40px', height: '2px', width: '40px', background: 'var(--color-secondary)', opacity: 0.3 }} />
                        </motion.div>
                    ))}
                </div>

                {/* Hidden Layers (Animated) */}
                <div style={{ position: 'relative', width: '200px', height: '250px', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                    {/* Floating Particles simulating data */}
                    {[...Array(5)].map((_, i) => (
                        <motion.div
                            key={i}
                            animate={{
                                x: [-100, 100],
                                y: [Math.sin(i) * 50, Math.cos(i) * 50],
                                opacity: [0, 1, 0]
                            }}
                            transition={{ duration: 2, repeat: Infinity, delay: i * 0.4, ease: "easeInOut" }}
                            style={{
                                position: 'absolute',
                                width: '8px',
                                height: '8px',
                                borderRadius: '50%',
                                background: 'var(--color-secondary)',
                                filter: 'blur(2px)'
                            }}
                        />
                    ))}

                    <div style={{
                        width: '120px', height: '120px',
                        border: '2px dashed var(--color-secondary)',
                        borderRadius: '50%',
                        display: 'flex', alignItems: 'center', justifyContent: 'center',
                        textAlign: 'center',
                        fontSize: '0.8rem',
                        color: 'var(--text-muted)'
                    }}>
                        Processing<br />(GRU)
                    </div>
                </div>

                {/* Output Layer */}
                <div style={{ display: 'flex', flexDirection: 'column', gap: '30px' }}>
                    {outputs.map((out, i) => (
                        <motion.div
                            key={out.id}
                            whileHover={{ scale: 1.1 }}
                            style={{
                                padding: '20px',
                                background: 'var(--color-primary)',
                                color: '#000',
                                borderRadius: '16px',
                                textAlign: 'center',
                                width: '160px',
                                boxShadow: '0 0 20px rgba(0,240,255,0.3)'
                            }}
                        >
                            <div style={{ fontWeight: 800, fontSize: '1.2rem' }}>Quality Index 5</div>
                            <div style={{ fontSize: '0.8rem', opacity: 0.8 }}>4500 kbps</div>
                        </motion.div>
                    ))}
                </div>
            </div>

            {/* Background Network Mesh */}
            <svg style={{ position: 'absolute', top: 0, left: 0, width: '100%', height: '100%', zIndex: 1, opacity: 0.1, pointerEvents: 'none' }}>
                <path d="M 200 60 C 350 60, 350 150, 500 150" stroke="white" fill="none" />
                <path d="M 200 150 C 350 150, 350 150, 500 150" stroke="white" fill="none" />
                <path d="M 200 240 C 350 240, 350 150, 500 150" stroke="white" fill="none" />
            </svg>
        </div>
    )
}

export default NeuralVisualizer
