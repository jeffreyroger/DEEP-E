import { motion } from 'framer-motion'
import { useState } from 'react'
import { Battery, Smartphone, Clock } from 'lucide-react'

const InteractiveBatteryChart = () => {
    const [duration, setDuration] = useState(1); // 1 = 1 hour

    return (
        <div style={{ padding: '40px', background: 'rgba(255, 255, 255, 0.02)', borderRadius: '24px', border: '1px solid rgba(255,255,255,0.05)' }}>
            <div style={{ textAlign: 'center', marginBottom: '40px' }}>
                <h3 style={{ fontSize: '1.8rem', marginBottom: '10px' }}>Interactive Battery Drain</h3>
                <p style={{ color: 'var(--text-secondary)' }}>Drag the slider to compare battery life over time.</p>
            </div>

            {/* Controls */}
            <div style={{ marginBottom: '60px', padding: '0 20px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '10px', fontSize: '1.1rem' }}>
                    <span style={{ display: 'flex', alignItems: 'center', gap: '8px' }}><Clock size={18} /> Duration: {duration} Hour{duration > 1 ? 's' : ''}</span>
                    <span style={{ color: 'var(--text-muted)' }}>Streaming 4K 60fps</span>
                </div>
                <input
                    type="range"
                    min="1" max="5" step="1"
                    value={duration}
                    onChange={(e) => setDuration(Number(e.target.value))}
                    style={{ width: '100%', accentColor: 'var(--color-accent)', cursor: 'pointer' }}
                />
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', color: 'var(--text-muted)', marginTop: '8px' }}>
                    <span>1h</span><span>2h</span><span>3h</span><span>4h</span><span>5h</span>
                </div>
            </div>

            {/* Comparison Visuals */}
            <div style={{ display: 'flex', justifyContent: 'space-around', alignItems: 'flex-end', height: '300px' }}>

                {/* Standard App */}
                <div style={{ width: '120px', textAlign: 'center' }}>
                    <div style={{ height: '220px', width: '80px', border: '4px solid #444', borderRadius: '12px', margin: '0 auto 16px', position: 'relative', background: '#222', padding: '4px' }}>
                        <motion.div
                            animate={{ height: `${Math.max(0, 100 - (duration * 20))}%`, backgroundColor: duration >= 4 ? 'var(--color-danger)' : '#fff' }}
                            style={{ width: '100%', position: 'absolute', bottom: '4px', left: '4px', right: '4px', borderRadius: '4px' }}
                        />
                        {/* Charging Icon / Warning */}
                        {duration >= 4 && (
                            <motion.div
                                initial={{ opacity: 0 }} animate={{ opacity: 1 }}
                                style={{ position: 'absolute', top: '50%', left: '50%', transform: 'translate(-50%, -50%)' }}
                            >
                                <Battery size={32} color="var(--color-danger)" />
                            </motion.div>
                        )}
                    </div>
                    <div style={{ fontWeight: 600, marginBottom: '4px' }}>Apps "X"</div>
                    <div style={{ color: duration >= 4 ? 'var(--color-danger)' : 'var(--text-secondary)' }}>
                        {Math.max(0, 100 - (duration * 20))}%
                    </div>
                </div>

                {/* DEEP-E */}
                <div style={{ width: '120px', textAlign: 'center' }}>
                    <div style={{ height: '220px', width: '80px', border: '4px solid var(--color-primary)', borderRadius: '12px', margin: '0 auto 16px', position: 'relative', background: '#222', padding: '4px', boxShadow: '0 0 20px rgba(0, 240, 255, 0.2)' }}>
                        <motion.div
                            animate={{ height: `${Math.max(0, 100 - (duration * 8))}%` }}
                            style={{ width: '100%', background: 'linear-gradient(to top, var(--color-primary), var(--color-accent))', position: 'absolute', bottom: '4px', left: '4px', right: '4px', borderRadius: '4px' }}
                        />
                    </div>
                    <div style={{ fontWeight: 600, marginBottom: '4px', color: 'var(--color-primary)' }}>DEEP-E</div>
                    <div style={{ color: 'var(--color-primary)' }}>
                        {Math.max(0, 100 - (duration * 8))}%
                    </div>
                </div>

            </div>

            <div style={{ textAlign: 'center', marginTop: '40px', paddingTop: '20px', borderTop: '1px solid rgba(255,255,255,0.1)' }}>
                <p style={{ fontSize: '1.2rem' }}>
                    <span style={{ color: 'var(--color-accent)', fontWeight: 'bold' }}>+{Math.round(((100 - duration * 8) - (100 - duration * 20)))}% extra battery</span>
                    {' '}after {duration} hours.
                </p>
            </div>
        </div>
    )
}

export default InteractiveBatteryChart
