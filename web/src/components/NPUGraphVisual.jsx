import { motion } from 'framer-motion'
import { Cpu, Server, WifiOff, Smartphone, Lock } from 'lucide-react'

const NPUGraphVisual = () => {
    return (
        <div style={{ height: '100%', display: 'flex', flexDirection: 'column', padding: '30px' }}>

            {/* Setup: Cloud vs On Device */}
            <div style={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '40px', position: 'relative' }}>

                {/* Cloud (Disabled) */}
                <div style={{ textAlign: 'center', opacity: 0.3, filter: 'grayscale(1)' }}>
                    <div style={{ width: '80px', height: '80px', border: '2px dashed #666', borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center', margin: '0 auto 10px' }}>
                        <Server size={32} />
                    </div>
                    <div style={{ fontSize: '0.9rem' }}>Cloud API</div>
                    <div style={{ color: 'var(--color-danger)', fontSize: '0.8rem', marginTop: '5px' }}>Too Slow</div>
                </div>

                {/* Comparison X */}
                <div style={{ fontSize: '2rem', color: '#444', fontWeight: 'bold' }}>vs</div>

                {/* On-Device (Active) */}
                <div style={{ textAlign: 'center', position: 'relative' }}>
                    <motion.div
                        animate={{ boxShadow: ['0 0 10px var(--color-primary)', '0 0 30px var(--color-primary)', '0 0 10px var(--color-primary)'] }}
                        transition={{ duration: 3, repeat: Infinity }}
                        style={{ width: '100px', height: '100px', background: 'var(--bg-deep)', border: '2px solid var(--color-primary)', borderRadius: '20px', display: 'flex', alignItems: 'center', justifyContent: 'center', margin: '0 auto 10px', position: 'relative', zIndex: 10 }}
                    >
                        <Cpu size={48} color="var(--color-primary)" />

                        {/* Lock Icon for Privacy */}
                        <div style={{ position: 'absolute', top: -10, right: -10, background: 'var(--bg-card)', padding: '4px', borderRadius: '50%', border: '1px solid var(--color-accent)' }}>
                            <Lock size={16} color="var(--color-accent)" />
                        </div>
                    </motion.div>
                    <div style={{ fontSize: '1.1rem', fontWeight: 'bold', color: 'var(--color-primary)' }}>Neural Engine</div>
                    <div style={{ color: 'var(--color-accent)', fontSize: '0.8rem', marginTop: '5px' }}>&lt;5ms Latency</div>

                    {/* Animated Data Particles swirling inside device */}
                    {[...Array(3)].map((_, i) => (
                        <motion.div
                            key={i}
                            animate={{ rotate: 360 }}
                            transition={{ duration: 2, repeat: Infinity, ease: 'linear', delay: i * 0.5 }}
                            style={{ position: 'absolute', top: '50%', left: '50%', width: '120px', height: '120px', border: '1px solid transparent', borderTop: '2px solid var(--color-primary)', borderRadius: '50%', x: '-50%', y: '-80%' }}
                        />
                    ))}
                </div>
            </div>

            {/* Explainer Badge */}
            <div style={{ marginTop: '20px', background: 'rgba(255,255,255,0.05)', borderRadius: '12px', padding: '15px', display: 'flex', alignItems: 'center', gap: '15px' }}>
                <WifiOff size={24} color="var(--text-secondary)" />
                <div style={{ textAlign: 'left' }}>
                    <div style={{ fontWeight: 'bold', fontSize: '0.9rem' }}>Offline Ready</div>
                    <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>No data leaves your phone. Full privacy.</div>
                </div>
            </div>
        </div>
    )
}

export default NPUGraphVisual
