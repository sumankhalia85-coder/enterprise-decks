'use client'
import dynamic from 'next/dynamic'
import { useDeckStore } from '@/lib/store'
import CosmosBackground from '@/components/CosmosBackground'
import ProgressOrbs from '@/components/ProgressOrbs'
import CustomCursor from '@/components/CustomCursor'
import StepEntry from '@/components/StepEntry'
import StepConfigure from '@/components/StepConfigure'
import StepClarify from '@/components/StepClarify'
import StepPreview from '@/components/StepPreview'
import StepExport from '@/components/StepExport'
import { AnimatePresence, motion } from 'framer-motion'

export default function Home() {
  const { step } = useDeckStore()
  const isPreview = step === 'preview'

  return (
    <main style={{ position: 'relative', minHeight: '100vh', background: '#020408' }}>
      <CosmosBackground />
      <CustomCursor />

      {/* Fixed top navbar */}
      {!isPreview && (
        <motion.header
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          style={{
            position: 'fixed',
            top: 0, left: 0, right: 0,
            zIndex: 50,
            background: 'rgba(2,4,8,0.85)',
            backdropFilter: 'blur(20px)',
            borderBottom: '1px solid rgba(0,212,255,0.1)',
          }}
        >
          <div style={{
            maxWidth: '1100px',
            margin: '0 auto',
            padding: '14px 24px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: '24px',
          }}>
            {/* Logo */}
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexShrink: 0 }}>
              <div style={{
                width: '32px', height: '32px',
                borderRadius: '8px',
                background: 'linear-gradient(135deg, rgba(0,212,255,0.25), rgba(123,47,190,0.25))',
                border: '1px solid rgba(0,212,255,0.3)',
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                fontSize: '14px', color: '#00d4ff',
              }}>✦</div>
              <span style={{
                fontFamily: 'Syne, sans-serif',
                fontWeight: 700,
                fontSize: '1.1rem',
                color: '#fff',
              }}>
                Deck<span className="gradient-text">Engine</span>
              </span>
            </div>

            {/* Progress orbs - centered */}
            <div style={{ flex: 1, maxWidth: '480px' }}>
              <ProgressOrbs />
            </div>

            {/* Status */}
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexShrink: 0 }}>
              <div style={{
                width: '7px', height: '7px', borderRadius: '50%',
                background: '#00d4ff',
                boxShadow: '0 0 8px #00d4ff',
                animation: 'orb-glow 2s ease-in-out infinite alternate',
              }} />
              <span style={{
                fontFamily: 'JetBrains Mono, monospace',
                fontSize: '0.65rem',
                color: 'rgba(255,255,255,0.35)',
                letterSpacing: '0.1em',
                textTransform: 'uppercase',
              }}>AI Active</span>
            </div>
          </div>
        </motion.header>
      )}

      {/* Preview has compact top bar */}
      {isPreview && (
        <div style={{
          position: 'fixed', top: '12px', left: '16px',
          zIndex: 50, display: 'flex', alignItems: 'center', gap: '16px',
        }}>
          <div style={{
            display: 'flex', alignItems: 'center', gap: '8px',
            padding: '8px 14px', borderRadius: '10px',
            background: 'rgba(2,4,8,0.9)',
            border: '1px solid rgba(0,212,255,0.2)',
            backdropFilter: 'blur(20px)',
          }}>
            <span style={{ color: '#00d4ff' }}>✦</span>
            <span style={{ fontFamily: 'Syne, sans-serif', fontWeight: 700, fontSize: '0.9rem', color: '#fff' }}>
              Deck<span className="gradient-text">Engine</span>
            </span>
          </div>
        </div>
      )}

      {/* Page content */}
      <div style={{ paddingTop: isPreview ? '0' : '72px' }}>
        <AnimatePresence mode="wait">
          <motion.div
            key={step}
            initial={{ opacity: 0, x: 30 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -30 }}
            transition={{ duration: 0.3, ease: [0.16, 1, 0.3, 1] }}
          >
            {step === 'entry'     && <StepEntry />}
            {step === 'configure' && <StepConfigure />}
            {step === 'clarify'   && <StepClarify />}
            {step === 'preview'   && <StepPreview />}
            {step === 'export'    && <StepExport />}
          </motion.div>
        </AnimatePresence>
      </div>
    </main>
  )
}
