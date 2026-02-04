import { motion } from 'framer-motion'
import { AlertTriangle, ShieldCheck, Thermometer, Activity } from 'lucide-react'

const ThermalShiftVisual = () => {
    return (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px', height: '100%', padding: '20px' }}>
            {/* Left: Legacy (Failure) */}
            <div style={{ background: 'rgba(255, 42, 109, 0.05)', borderRadius: '16px', padding: '20px', position: 'relative', overflow: 'hidden' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '20px', color: 'var(--color-danger)' }}>
                    <span style={{ fontWeight: 'bold' }}>Legacy App</span>
                    <AlertTriangle size={20} />
                </div>

                {/* Visualizing the "Crash" */}
                <div style={{ position: 'relative', height: '120px', display: 'flex', alignItems: 'flex-end', gap: '4px' }}>
                    {/* Bitrate Bars */}
                    {[80, 85, 90, 95, 20, 10, 10].map((h, i) => (
                        <motion.div
                            key={i}
                            initial={{ height: '10%' }}
                            whileInView={{ height: `${h}%` }}
                            transition={{ duration: 0.5, delay: i * 0.3 }}
                            style={{
                                flex: 1,
                                background: i > 3 ? 'var(--color-danger)' : '#fff',
                                opacity: i > 3 ? 0.5 : 0.8,
                                borderRadius: '4px'
                            }}
                        />
                    ))}
                    {/* Crash Overlay */}
                    <motion.div
                        initial={{ opacity: 0 }}
                        whileInView={{ opacity: 1 }}
                        transition={{ delay: 1.5, duration: 0.2 }}
                        style={{ position: 'absolute', top: '20px', left: 0, right: 0, textAlign: 'center', color: 'var(--color-danger)', fontWeight: 'bold', background: 'rgba(0,0,0,0.8)', padding: '5px' }}
                    >
                        THROTTLED
                    </motion.div>
                </div>

                <div style={{ marginTop: '20px', fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
                        <Thermometer size={14} color="var(--color-danger)" />
                        <span>Temp: <strong>Critical (57°C)</strong></span>
                    </div>
                </div>
            </div>

            {/* Right: DEEP-E (Success) */}
            <div style={{ background: 'rgba(0, 240, 255, 0.05)', borderRadius: '16px', padding: '20px', position: 'relative', border: '1px solid rgba(0,240,255,0.2)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '20px', color: 'var(--color-primary)' }}>
                    <span style={{ fontWeight: 'bold' }}>DEEP-E</span>
                    <ShieldCheck size={20} />
                </div>

                {/* Visualizing the "Surf" */}
                <div style={{ position: 'relative', height: '120px', display: 'flex', alignItems: 'flex-end', gap: '4px' }}>
                    {/* Bitrate Bars - Steady High Quality */}
                    {[70, 75, 72, 74, 73, 75, 74].map((h, i) => (
                        <motion.div
                            key={i}
                            initial={{ height: '10%' }}
                            whileInView={{ height: `${h}%` }}
                            transition={{ duration: 0.5, delay: i * 0.1 }} // Faster, steady
                            style={{
                                flex: 1,
                                background: 'var(--color-primary)',
                                borderRadius: '4px'
                            }}
                        />
                    ))}
                </div>

                <div style={{ marginTop: '20px', fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
                        <Thermometer size={14} color="var(--color-primary)" />
                        <span>Temp: <strong>Optimal (51°C)</strong></span>
                    </div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <Activity size={14} color="var(--color-primary)" />
                        <span><strong>Thermal Surfing Active</strong></span>
                    </div>
                </div>
            </div>
        </div>
    )
}

export default ThermalShiftVisual
