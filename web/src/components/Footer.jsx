const Footer = () => {
    return (
        <footer style={{ borderTop: '1px solid rgba(255,255,255,0.1)', padding: '60px 0', marginTop: '100px', background: 'var(--bg-deep)' }}>
            <div className="container" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '20px' }}>
                <div>
                    <h4 style={{ fontSize: '1.2rem', marginBottom: '8px' }}>ThermalEcho</h4>
                    <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>Advanced Agentic Coding Project</p>
                </div>
                <div style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>
                    &copy; 2026 Deep-E Research. All rights reserved.
                </div>
            </div>
        </footer>
    )
}

export default Footer
