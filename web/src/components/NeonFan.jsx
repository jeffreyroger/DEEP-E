import { motion } from 'framer-motion'
import { Fan as FanIcon } from 'lucide-react'

const NeonFan = () => {
    return (
        <div style={{ position: 'relative', display: 'inline-block' }}>
            {/* Simple Fan (Lucide Icon) */}
            <motion.div
                style={{
                    position: 'absolute',
                    top: '50%',
                    left: '50%',
                    x: '-50%',
                    y: '-48%',
                    width: '600px',
                    height: '600px',
                    zIndex: -1,
                    opacity: 0.8,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    filter: 'drop-shadow(0 0 30px var(--color-primary))'
                }}
                animate={{ rotate: 360 }}
                transition={{ duration: 4, repeat: Infinity, ease: 'linear' }} // Slower speed (4s)
            >
                <div style={{ width: '100%', height: '100%', color: 'var(--color-primary)' }}>
                    {/* SVG extracted from Lucide 'Fan' for better scaling control if needed, or just wrapping the component */}
                    <FanIcon size={600} strokeWidth={1} />
                </div>
            </motion.div>

            {/* Dynamic Pulse Behind */}
            <motion.div
                animate={{ scale: [1, 1.1, 1], opacity: [0.2, 0.4, 0.2] }}
                transition={{ duration: 3, repeat: Infinity, ease: 'easeInOut' }}
                style={{
                    position: 'absolute',
                    top: '50%',
                    left: '50%',
                    transform: 'translate(-50%, -50%)',
                    width: '500px',
                    height: '500px',
                    borderRadius: '50%',
                    background: 'radial-gradient(circle, var(--color-primary) 0%, transparent 65%)',
                    zIndex: -2,
                    filter: 'blur(80px)'
                }}
            />

            <h1 className="glow-text" style={{ fontSize: '4.5rem', marginBottom: '24px', lineHeight: 1.1, position: 'relative' }}>
                <motion.span
                    initial={{ x: 100, opacity: 0 }}
                    animate={{ x: 0, opacity: 1 }}
                    transition={{ duration: 1, ease: "easeOut" }}
                    style={{ display: 'inline-block' }}
                >
                    DEEP-E
                </motion.span>
                <br />
                <span className="text-gradient" style={{ fontSize: '3rem' }}>Mobile Intelligence.</span>
            </h1>
        </div>
    )
}

export default NeonFan
