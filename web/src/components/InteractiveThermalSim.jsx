import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import { Thermometer, Zap, Activity } from 'lucide-react'

const InteractiveThermalSim = () => {
    const [power, setPower] = useState(30) // Watts (simulated scaled)
    const [isDeepEActive, setIsDeepEActive] = useState(false)
    const [dataPoints, setDataPoints] = useState([])

    // Constants for simulation
    const R_th = 2.5 // Thermal Resistance
    const C_th = 100 // Thermal Capacitance
    const T_amb = 25 // Ambient Temp
    const T_limit = 50 // Throttling Limit

    // Simulate loop
    useEffect(() => {
        let temp = 30
        let time = 0
        const points = []

        for (let i = 0; i < 60; i++) {
            // Logic: Deep-E cuts power if Temp > Limit - Margin
            let currentPower = power
            const safetyMargin = 3

            if (isDeepEActive && temp > (T_limit - safetyMargin)) {
                currentPower = Math.max(power * 0.2, 5) // Throttle down/ Smart control
            }

            // Physics Eq: dT/dt = (Power - (T - Tamb)/R) / C
            const dissipation = (temp - T_amb) / R_th
            const netHeat = currentPower - dissipation
            const dT = netHeat / C_th

            temp = temp + dT * 5 // 5 sec steps
            points.push({ time: i, temp: temp, power: currentPower })
            time++
        }
        setDataPoints(points)
    }, [power, isDeepEActive])

    return (
        <div className="glass" style={{ padding: '30px', borderRadius: '24px', background: 'rgba(0,0,0,0.3)', border: '1px solid rgba(255,255,255,0.1)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '30px' }}>
                <h3 style={{ margin: 0, display: 'flex', alignItems: 'center', gap: '10px' }}>
                    <Activity size={24} color="var(--color-accent)" />
                    Thermal Veto Simulator
                </h3>
                <button
                    onClick={() => setIsDeepEActive(!isDeepEActive)}
                    style={{
                        padding: '10px 20px',
                        borderRadius: '20px',
                        border: 'none',
                        background: isDeepEActive ? 'var(--color-primary)' : 'rgba(255,255,255,0.1)',
                        color: isDeepEActive ? '#000' : '#fff',
                        fontWeight: 'bold',
                        cursor: 'pointer',
                        transition: 'all 0.3s'
                    }}
                >
                    DEEP-E Safety: {isDeepEActive ? 'ON' : 'OFF'}
                </button>
            </div>

            <div style={{ display: 'flex', gap: '40px' }}>
                {/* Controls */}
                <div style={{ width: '200px' }}>
                    <label style={{ display: 'block', marginBottom: '10px', color: 'var(--text-secondary)' }}>
                        <Zap size={16} style={{ verticalAlign: 'middle', marginRight: '8px' }} />
                        SoC Power Load
                    </label>
                    <input
                        type="range"
                        min="10"
                        max="80"
                        value={power}
                        onChange={(e) => setPower(Number(e.target.value))}
                        style={{ width: '100%', accentColor: 'var(--color-accent)' }}
                    />
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '5px', fontSize: '0.9rem', color: 'var(--text-muted)' }}>
                        <span>Low</span>
                        <span>{power}%</span>
                        <span>High</span>
                    </div>

                    <div style={{ marginTop: '30px', fontSize: '0.9rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                        <strong>Try this:</strong> Crank the Power to High. <br /><br />
                        Without DEEP-E, the device hits the red line (50°C) and overheats. <br />
                        With DEEP-E, it creates a custom throttle curve to stay safe.
                    </div>
                </div>

                {/* Graph Visualization */}
                <div style={{ flex: 1, height: '250px', position: 'relative' }}>
                    <div style={{
                        position: 'absolute',
                        left: 0, right: 0, top: 0, bottom: 0,
                        borderLeft: '2px solid rgba(255,255,255,0.1)',
                        borderBottom: '2px solid rgba(255,255,255,0.1)'
                    }}>
                        {/* Threshold Line */}
                        <div style={{
                            position: 'absolute',
                            top: `${100 - (T_limit / 80) * 100}%`,
                            left: 0, right: 0,
                            borderTop: '2px dashed var(--color-danger)',
                            opacity: 0.5
                        }}>
                            <span style={{ position: 'absolute', right: 0, top: '-20px', color: 'var(--color-danger)', fontSize: '0.8rem' }}>Thermal Limit (57°C)</span>
                        </div>

                        {/* Chart SVG */}
                        <svg width="100%" height="100%" viewBox="0 0 60 100" preserveAspectRatio="none" style={{ overflow: 'visible' }}>
                            <path
                                d={`M ${dataPoints.map(p => `${p.time},${100 - (p.temp / 80) * 100}`).join(' L ')}`}
                                fill="none"
                                stroke={isDeepEActive ? 'var(--color-primary)' : 'var(--color-danger)'}
                                strokeWidth="3"
                                strokeLinecap="round"
                            />
                            {/* Area fill */}
                            <path
                                d={`M 0,100 L ${dataPoints.map(p => `${p.time},${100 - (p.temp / 80) * 100}`).join(' L ')} L 60,100 Z`}
                                fill={isDeepEActive ? 'var(--color-primary)' : 'var(--color-danger)'}
                                opacity="0.1"
                            />
                        </svg>
                    </div>
                </div>
            </div>
        </div>
    )
}

export default InteractiveThermalSim
