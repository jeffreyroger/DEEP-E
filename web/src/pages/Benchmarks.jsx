import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'
import { motion } from 'framer-motion'
import { AlertTriangle, CheckCircle } from 'lucide-react'
import InteractiveBatteryChart from '../components/InteractiveBatteryChart'

const comparisonData = [
    { name: 'DEEP-E', temp: 51.8, survival: 1214, fill: '#00E676' },
    { name: 'Pure RL (Deep-E)', temp: 55.5, survival: 1216, fill: '#7000FF' },
    { name: 'BOLA (Baseline)', temp: 70.1, survival: 914, fill: '#FF2A6D' },
]

const Benchmarks = () => {
    return (
        <div className="container" style={{ paddingBottom: '80px' }}>
            <div style={{ textAlign: 'center', marginBottom: '80px' }}>
                <h1 style={{ fontSize: '3.5rem', marginBottom: '20px' }}>Performance Benchmarks</h1>
                <p style={{ fontSize: '1.2rem', color: 'var(--text-secondary)', maxWidth: '700px', margin: '0 auto' }}>
                    Tested on High-Fidelity Android Simulation (Smartphone Profile).
                </p>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(500px, 1fr))', gap: '32px' }}>

                {/* Temperature Comparison */}
                <div className="glass" style={{ padding: '40px' }}>
                    <h3 style={{ marginBottom: '20px', display: 'flex', justifyContent: 'space-between' }}>
                        Max Temperature
                        <span style={{ fontSize: '0.9rem', color: 'var(--text-muted)' }}>Lower is Better</span>
                    </h3>
                    <p style={{ color: 'var(--text-secondary)', marginBottom: '30px' }}>
                        DEEP-E keeps the device ~18°C cooler than baseline algorithms and ~4°C cooler than pure RL.
                    </p>
                    <div style={{ height: '350px', width: '100%' }}>
                        <ResponsiveContainer>
                            <BarChart data={comparisonData} layout="vertical">
                                <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="rgba(255,255,255,0.1)" />
                                <XAxis type="number" domain={[0, 80]} stroke="var(--text-muted)" />
                                <YAxis dataKey="name" type="category" stroke="var(--text-primary)" width={120} tick={{ fontSize: 12 }} />
                                <Tooltip
                                    contentStyle={{ background: 'var(--bg-deep)', border: '1px solid rgba(255,255,255,0.1)' }}
                                    cursor={{ fill: 'rgba(255,255,255,0.05)' }}
                                />
                                <Bar dataKey="temp" name="Max Temp (°C)" radius={[0, 4, 4, 0]} barSize={24} />
                            </BarChart>
                        </ResponsiveContainer>
                    </div>
                </div>

                {/* Survival Comparison */}
                <div className="glass" style={{ padding: '40px' }}>
                    <h3 style={{ marginBottom: '20px', display: 'flex', justifyContent: 'space-between' }}>
                        Playback Survival
                        <span style={{ fontSize: '0.9rem', color: 'var(--text-muted)' }}>Higher is Better</span>
                    </h3>
                    <p style={{ color: 'var(--text-secondary)', marginBottom: '30px' }}>
                        BOLA crashes after ~15 mins (914s) due to thermal shutdown. DEEP-E runs indefinitely.
                    </p>
                    <div style={{ height: '350px', width: '100%' }}>
                        <ResponsiveContainer>
                            <BarChart data={comparisonData}>
                                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="rgba(255,255,255,0.1)" />
                                <XAxis dataKey="name" stroke="var(--text-muted)" tick={{ fontSize: 12 }} />
                                <YAxis stroke="var(--text-muted)" />
                                <Tooltip
                                    contentStyle={{ background: 'var(--bg-deep)', border: '1px solid rgba(255,255,255,0.1)' }}
                                    cursor={{ fill: 'rgba(255,255,255,0.05)' }}
                                />
                                <Bar dataKey="survival" name="Duration (s)" fill="var(--color-primary)" radius={[4, 4, 0, 0]} barSize={32} />
                            </BarChart>
                        </ResponsiveContainer>
                    </div>
                </div>
            </div>

            <div style={{ marginTop: '40px', display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '32px' }}>
                <div className="glass" style={{ padding: '30px', borderLeft: '4px solid var(--color-danger)' }}>
                    <div style={{ display: 'flex', gap: '16px', alignItems: 'center', marginBottom: '16px' }}>
                        <AlertTriangle color="var(--color-danger)" />
                        <h3 style={{ margin: 0 }}>Baseline Failure Mode</h3>
                    </div>
                    <p style={{ color: 'var(--text-secondary)' }}>
                        Legacy algorithms (BOLA, Pensieve) greedily maximize bitrate. On modern 4K phones, this drives the SoC to 70°C+, triggering the OS thermal throttling and eventual app shutdown.
                    </p>
                </div>
                <div className="glass" style={{ padding: '30px', borderLeft: '4px solid var(--color-accent)' }}>
                    <div style={{ display: 'flex', gap: '16px', alignItems: 'center', marginBottom: '16px' }}>
                        <CheckCircle color="var(--color-accent)" />
                        <h3 style={{ margin: 0 }}>DEEP-E Success Mode</h3>
                    </div>
                    <p style={{ color: 'var(--text-secondary)' }}>
                        By sacrificing marginal quality (2.2 Mbps vs 3.5 Mbps peaks) during heat spikes, DEEP-E maintains the device in a continuous safe state, ensuring the video never stops.
                    </p>
                </div>
            </div>

            {/* Interactive Battery Simulation */}
            <div style={{ gridColumn: '1 / -1', marginTop: '60px' }}>
                <InteractiveBatteryChart />
            </div>
        </div>
    )
}

export default Benchmarks
