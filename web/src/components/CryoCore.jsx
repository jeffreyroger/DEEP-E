import { motion } from 'framer-motion'

const CryoCore = () => {
    return (
        <div style={{ position: 'relative', display: 'inline-block', padding: '40px 0' }}>

            {/* Core Visuals (Absolute Background) */}
            <div style={{
                position: 'absolute',
                top: '50%',
                left: '20%', // Offset slightly to align with text
                transform: 'translate(-50%, -50%)',
                width: '600px',
                height: '600px',
                zIndex: -1,
                pointerEvents: 'none'
            }}>
                {/* 1. Ambient Cold Glow */}
                <div style={{
                    position: 'absolute',
                    inset: 0,
                    background: 'radial-gradient(circle, rgba(0, 240, 255, 0.15) 0%, transparent 60%)',
                    filter: 'blur(40px)',
                }} />

                {/* 2. Rotating Frost Rings */}
                {[...Array(3)].map((_, i) => (
                    <motion.div
                        key={i}
                        style={{
                            position: 'absolute',
                            top: '50%', left: '50%',
                            x: '-50%', y: '-50%',
                            width: `${300 + i * 80}px`,
                            height: `${300 + i * 80}px`,
                            border: `1px solid rgba(0, 240, 255, ${0.4 - i * 0.1})`,
                            borderRadius: i % 2 === 0 ? '50%' : '40%', // Mix of circles and squircles
                            boxShadow: `0 0 20px rgba(0, 240, 255, ${0.1})`,
                        }}
                        animate={{
                            rotate: i % 2 === 0 ? 360 : -360,
                            scale: [1, 1.02, 1]
                        }}
                        transition={{
                            rotate: { duration: 25 + i * 10, repeat: Infinity, ease: 'linear' },
                            scale: { duration: 4, repeat: Infinity, ease: 'easeInOut' }
                        }}
                    >
                        {/* Decorative icy bits on the rings */}
                        <div style={{ position: 'absolute', top: '-4px', left: '50%', width: '8px', height: '8px', background: 'white', borderRadius: '50%', boxShadow: '0 0 10px white' }} />
                    </motion.div>
                ))}

                {/* 3. Central Cryo Geometric Core */}
                <motion.div
                    style={{
                        position: 'absolute',
                        top: '50%', left: '50%', x: '-50%', y: '-50%',
                        width: '180px', height: '180px',
                        display: 'flex', alignItems: 'center', justifyContent: 'center'
                    }}
                    animate={{ rotate: -360 }}
                    transition={{ duration: 30, repeat: Infinity, ease: 'linear' }}
                >
                    <svg viewBox="0 0 100 100" width="100%" height="100%" style={{ overflow: 'visible' }}>
                        {/* Hexagonal Lattice */}
                        <path d="M50 0 L93 25 L93 75 L50 100 L7 75 L7 25 Z" fill="none" stroke="rgba(0,255,255,0.5)" strokeWidth="1" />
                        <path d="M50 10 L85 30 L85 70 L50 90 L15 70 L15 30 Z" fill="rgba(0,255,255,0.05)" stroke="rgba(0,255,255,0.3)" strokeWidth="1" />

                        {/* Beams */}
                        <path d="M50 50 L50 0 M50 50 L93 25 M50 50 L93 75 M50 50 L50 100 M50 50 L7 75 M50 50 L7 25" stroke="rgba(0,255,255,0.3)" strokeWidth="0.5" />
                    </svg>
                </motion.div>

                {/* 4. Floating Snow Particles */}
                {[...Array(6)].map((_, i) => (
                    <motion.div
                        key={`snow-${i}`}
                        style={{
                            position: 'absolute',
                            width: '4px', height: '4px',
                            background: 'white',
                            borderRadius: '50%',
                            boxShadow: '0 0 5px white',
                            top: '50%', left: '50%'
                        }}
                        animate={{
                            y: [0, -200 - Math.random() * 100],
                            x: [0, (Math.random() - 0.5) * 100],
                            opacity: [0, 1, 0],
                            scale: [0, 1.5, 0]
                        }}
                        transition={{
                            duration: 3 + Math.random() * 2,
                            repeat: Infinity,
                            delay: i * 0.5,
                            ease: "easeOut"
                        }}
                    />
                ))}
            </div>

            {/* Title Text */}
            <h1 className="glow-text" style={{ fontSize: '4.5rem', marginBottom: '24px', lineHeight: 1.1, position: 'relative' }}>
                <motion.span
                    initial={{ x: 100, opacity: 0 }}
                    animate={{ x: 0, opacity: 1 }}
                    transition={{ duration: 1, ease: "easeOut" }}
                    style={{ display: 'inline-block', textShadow: '0 0 30px rgba(0,240,255,0.5)' }}
                >
                    DEEP-E
                </motion.span>
                <br />
                <span className="text-gradient" style={{ fontSize: '3rem', backgroundImage: 'linear-gradient(to right, #fff, #00f0ff)' }}>
                    Absolute Zero.
                </span>
            </h1>
        </div>
    )
}

export default CryoCore
