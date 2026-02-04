import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, LineChart, Line } from 'recharts'
import trainingData from '../data/training.json'
import { motion } from 'framer-motion'

// Manual data mapping from our known results if mapped structure is complex, 
// strictly using the values from report for consistency.
const comparisonData = [
    { name: 'ThermalEcho', temp: 51.8, survival: 1214, fill: '#00E676' },
    { name: 'Deep-E', temp: 55.5, survival: 1216, fill: '#7000FF' },
    { name: 'BOLA', temp: 70.1, survival: 914, fill: '#FF2A6D' },
]

const Dashboard = () => {
    return (
        <section id="dashboard" className="container" style={{ padding: '100px 24px' }}>
            <motion.div
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
            >
                <span style={{ color: 'var(--color-primary)', fontWeight: 600, letterSpacing: '1px' }}>PERFORMANCE</span>
                <h2 style={{ fontSize: '2.5rem', marginBottom: '40px' }}>Evaluation Results</h2>
            </motion.div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(500px, 1fr))', gap: '24px' }}>

                {/* Temperature Comparison */}
                <div className="glass" style={{ padding: '32px' }}>
                    <h3 style={{ marginBottom: '20px' }}>Peak Temperature (°C)</h3>
                    <p style={{ color: 'var(--text-secondary)', marginBottom: '20px', fontSize: '0.9rem' }}>
                        ThermalEcho maintains the device significantly below the 60°C heating wall compared to baselines.
                    </p>
                    <div style={{ height: '300px', width: '100%' }}>
                        <ResponsiveContainer>
                            <BarChart data={comparisonData} layout="vertical">
                                <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="rgba(255,255,255,0.1)" />
                                <XAxis type="number" domain={[0, 80]} stroke="var(--text-muted)" />
                                <YAxis dataKey="name" type="category" stroke="var(--text-primary)" width={100} />
                                <Tooltip
                                    contentStyle={{ background: 'var(--bg-deep)', border: '1px solid rgba(255,255,255,0.1)' }}
                                    cursor={{ fill: 'rgba(255,255,255,0.05)' }}
                                />
                                <Bar dataKey="temp" name="Max Temp (°C)" radius={[0, 4, 4, 0]} barSize={32} />
                            </BarChart>
                        </ResponsiveContainer>
                    </div>
                </div>

                {/* Survival Comparison */}
                <div className="glass" style={{ padding: '32px' }}>
                    <h3 style={{ marginBottom: '20px' }}>Survival Time (s)</h3>
                    <p style={{ color: 'var(--text-secondary)', marginBottom: '20px', fontSize: '0.9rem' }}>
                        Both Deep-E and ThermalEcho achieve infinite playback (test capped at ~1215s), while BOLA crashes.
                    </p>
                    <div style={{ height: '300px', width: '100%' }}>
                        <ResponsiveContainer>
                            <BarChart data={comparisonData}>
                                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="rgba(255,255,255,0.1)" />
                                <XAxis dataKey="name" stroke="var(--text-muted)" />
                                <YAxis stroke="var(--text-muted)" />
                                <Tooltip
                                    contentStyle={{ background: 'var(--bg-deep)', border: '1px solid rgba(255,255,255,0.1)' }}
                                    cursor={{ fill: 'rgba(255,255,255,0.05)' }}
                                />
                                <Bar dataKey="survival" name="Duration (s)" fill="var(--color-primary)" radius={[4, 4, 0, 0]} barSize={40} />
                            </BarChart>
                        </ResponsiveContainer>
                    </div>
                </div>

            </div>
        </section>
    )
}

export default Dashboard
