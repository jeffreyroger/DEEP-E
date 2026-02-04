import { Link, useLocation } from 'react-router-dom'
import { motion } from 'framer-motion'
import Fan from './Fan'
import Footer from './Footer'
import Cursor from './Cursor'

const Layout = ({ children }) => {
    const location = useLocation()

    return (
        <div className="app">
            <Cursor />
            <nav className="glass" style={{
                position: 'fixed',
                top: 20,
                left: '50%',
                transform: 'translateX(-50%)',
                zIndex: 100,
                padding: '12px 24px',
                width: '90%',
                maxWidth: '1200px',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center'
            }}>
                <Link to="/" style={{ textDecoration: 'none', color: 'white' }}>
                    <div style={{ fontWeight: 700, fontSize: '1.2rem', fontFamily: 'var(--font-heading)' }}>
                        DEEP-<span style={{ color: 'var(--color-primary)' }}>E</span>
                    </div>
                </Link>
                <div style={{ display: 'flex', gap: '24px', fontSize: '0.9rem' }}>
                    <Link to="/technology" style={{
                        color: location.pathname === '/technology' ? 'var(--color-primary)' : 'var(--text-secondary)',
                        textDecoration: 'none',
                        fontWeight: location.pathname === '/technology' ? 600 : 400
                    }}>Technology</Link>
                    <Link to="/benchmarks" style={{
                        color: location.pathname === '/benchmarks' ? 'var(--color-primary)' : 'var(--text-secondary)',
                        textDecoration: 'none',
                        fontWeight: location.pathname === '/benchmarks' ? 600 : 400
                    }}>Benchmarks</Link>
                    <a href="#" style={{ color: 'var(--color-primary)', textDecoration: 'none', fontWeight: 600 }}>Get SDK</a>
                </div>
            </nav>

            <Fan />

            <main style={{ minHeight: '100vh', paddingTop: '100px' }}>
                {children}
            </main>

            <Footer />
        </div>
    )
}

export default Layout
