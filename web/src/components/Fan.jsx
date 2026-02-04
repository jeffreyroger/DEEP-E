import { motion, useScroll, useTransform } from 'framer-motion'
import { Fan as FanIcon } from 'lucide-react'

const Fan = () => {
    const { scrollY } = useScroll()
    const rotate = useTransform(scrollY, [0, 5000], [0, 360 * 5]) // 5 rotations over 5000px

    return (
        <div style={{
            position: 'fixed',
            bottom: '40px',
            right: '40px',
            zIndex: 50,
            pointerEvents: 'none'
        }}>
            <motion.div style={{ rotate }}>
                <div style={{
                    filter: 'drop-shadow(0 0 15px var(--color-primary))',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center'
                }}>
                    <FanIcon size={64} color="var(--color-primary)" />
                </div>
            </motion.div>
        </div>
    )
}

export default Fan
