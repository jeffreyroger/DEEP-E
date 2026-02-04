import { BrowserRouter as Router, Routes, Route } from 'react-router-dom'
import './styles/main.css'
import Layout from './components/Layout'
import Home from './pages/Home'
import Technology from './pages/Technology'
import Benchmarks from './pages/Benchmarks'

import ScrollToTop from './components/ScrollToTop' // Helper needed for scroll reset

function App() {
  return (
    <Router>
      <ScrollToTop />
      <Layout>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/technology" element={<Technology />} />
          <Route path="/benchmarks" element={<Benchmarks />} />
        </Routes>
      </Layout>
    </Router>
  )
}

export default App
