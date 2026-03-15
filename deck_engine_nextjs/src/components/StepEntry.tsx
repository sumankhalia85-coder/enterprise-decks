'use client'
import { useDeckStore, DeckType } from '@/lib/store'
import { motion } from 'framer-motion'

const DECK_TYPES: { type: DeckType; icon: string; desc: string; tag: string }[] = [
  { type: 'Executive Review',       icon: '◈', desc: 'Board-ready performance summary with KPIs',   tag: 'C-SUITE'   },
  { type: 'Strategy Presentation',  icon: '⟁', desc: 'Multi-year roadmap & strategic priorities',   tag: 'PLANNING'  },
  { type: 'Investor Deck',          icon: '◆', desc: 'Fundraising narrative with metrics & vision',  tag: 'FUNDING'   },
  { type: 'Sales Pitch',            icon: '◎', desc: 'Compelling value proposition & ROI story',     tag: 'GTM'       },
  { type: 'Research Insights',      icon: '⊕', desc: 'Data-driven findings & analysis summary',      tag: 'ANALYTICS' },
  { type: 'Custom Deck',            icon: '✦', desc: 'Fully customized presentation structure',      tag: 'CUSTOM'    },
]

export default function StepEntry() {
  const { deckType, setDeckType, setStep } = useDeckStore()

  return (
    <div style={{
      minHeight: 'calc(100vh - 72px)',
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '48px 24px',
      position: 'relative',
      zIndex: 10,
    }}>

      {/* Hero section */}
      <motion.div
        initial={{ opacity: 0, y: -30 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.7, ease: [0.16, 1, 0.3, 1] }}
        style={{ textAlign: 'center', marginBottom: '56px', maxWidth: '700px' }}
      >
        {/* Label */}
        <div style={{
          fontFamily: 'JetBrains Mono, monospace',
          fontSize: '0.65rem',
          fontWeight: 500,
          letterSpacing: '0.2em',
          textTransform: 'uppercase',
          color: '#00d4ff',
          marginBottom: '20px',
        }}>
          AI-Powered Presentation Intelligence
        </div>

        {/* Title */}
        <h1 style={{
          fontFamily: 'Syne, sans-serif',
          fontWeight: 800,
          fontSize: 'clamp(3rem, 8vw, 5.5rem)',
          lineHeight: 1,
          color: '#fff',
          marginBottom: '20px',
          letterSpacing: '-2px',
        }}>
          <span style={{
            background: 'linear-gradient(135deg, #00d4ff, #7b2fbe)',
            WebkitBackgroundClip: 'text',
            WebkitTextFillColor: 'transparent',
            backgroundClip: 'text',
          }}>Deck</span>
          {' '}Engine
        </h1>

        {/* Subtitle */}
        <p style={{
          fontFamily: 'DM Sans, sans-serif',
          fontSize: '1.1rem',
          color: 'rgba(255,255,255,0.45)',
          lineHeight: 1.6,
          marginBottom: '40px',
        }}>
          Transform ideas into{' '}
          <span style={{ color: '#00d4ff' }}>enterprise-grade narratives</span>
          {' '}with AI-driven brand consistency
        </p>

        {/* Stats row */}
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '48px' }}>
          {[['5', 'Slide Themes'], ['7', 'Layout Types'], ['GPT-4o', 'Powered']].map(([val, label]) => (
            <div key={label} style={{ textAlign: 'center' }}>
              <div style={{
                fontFamily: 'Syne, sans-serif',
                fontWeight: 800,
                fontSize: '1.6rem',
                color: '#00d4ff',
                textShadow: '0 0 15px rgba(0,212,255,0.6)',
              }}>{val}</div>
              <div style={{
                fontFamily: 'JetBrains Mono, monospace',
                fontSize: '0.6rem',
                color: 'rgba(255,255,255,0.3)',
                textTransform: 'uppercase',
                letterSpacing: '0.1em',
                marginTop: '4px',
              }}>{label}</div>
            </div>
          ))}
        </div>
      </motion.div>

      {/* Deck type grid */}
      <div style={{ width: '100%', maxWidth: '960px' }}>
        <motion.p
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.3 }}
          style={{
            textAlign: 'center',
            fontFamily: 'JetBrains Mono, monospace',
            fontSize: '0.7rem',
            color: 'rgba(255,255,255,0.3)',
            letterSpacing: '0.15em',
            textTransform: 'uppercase',
            marginBottom: '28px',
          }}
        >
          — What are you preparing today? —
        </motion.p>

        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(3, 1fr)',
          gap: '16px',
        }}>
          {DECK_TYPES.map((dt, i) => {
            const isSelected = deckType === dt.type
            return (
              <motion.button
                key={dt.type}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.1 + i * 0.07, duration: 0.5, ease: [0.16,1,0.3,1] }}
                onClick={() => setDeckType(dt.type)}
                style={{
                  background: isSelected
                    ? 'rgba(0,212,255,0.1)'
                    : 'rgba(10,22,40,0.7)',
                  backdropFilter: 'blur(20px)',
                  border: isSelected
                    ? '1px solid #00d4ff'
                    : '1px solid rgba(0,212,255,0.1)',
                  borderRadius: '16px',
                  padding: '24px 20px',
                  textAlign: 'left',
                  cursor: 'pointer',
                  transition: 'all 0.25s ease',
                  boxShadow: isSelected ? '0 0 25px rgba(0,212,255,0.2)' : 'none',
                  position: 'relative',
                  overflow: 'hidden',
                }}
                whileHover={{ y: -3, borderColor: 'rgba(0,212,255,0.4)' }}
              >
                {/* Tag badge */}
                <div style={{
                  display: 'inline-flex',
                  padding: '3px 10px',
                  borderRadius: '100px',
                  background: 'rgba(0,212,255,0.1)',
                  border: '1px solid rgba(0,212,255,0.25)',
                  fontFamily: 'JetBrains Mono, monospace',
                  fontSize: '0.6rem',
                  color: '#00d4ff',
                  letterSpacing: '0.05em',
                  textTransform: 'uppercase',
                  marginBottom: '16px',
                }}>{dt.tag}</div>

                {/* Icon */}
                <div style={{
                  fontSize: '2rem',
                  marginBottom: '10px',
                  color: isSelected ? '#00d4ff' : 'rgba(255,255,255,0.25)',
                  transition: 'color 0.3s ease',
                  textShadow: isSelected ? '0 0 15px rgba(0,212,255,0.7)' : 'none',
                }}>{dt.icon}</div>

                {/* Title */}
                <h3 style={{
                  fontFamily: 'Syne, sans-serif',
                  fontWeight: 700,
                  fontSize: '1rem',
                  color: isSelected ? '#00d4ff' : '#fff',
                  marginBottom: '8px',
                  transition: 'color 0.3s ease',
                }}>{dt.type}</h3>

                {/* Desc */}
                <p style={{
                  fontFamily: 'DM Sans, sans-serif',
                  fontSize: '0.82rem',
                  color: 'rgba(255,255,255,0.4)',
                  lineHeight: 1.5,
                }}>{dt.desc}</p>

                {/* Selected dot */}
                {isSelected && (
                  <div style={{
                    position: 'absolute',
                    top: '16px', right: '16px',
                    width: '8px', height: '8px',
                    borderRadius: '50%',
                    background: '#00d4ff',
                    boxShadow: '0 0 10px #00d4ff',
                  }} />
                )}
              </motion.button>
            )
          })}
        </div>

        {/* CTA button */}
        {deckType && (
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4 }}
            style={{ display: 'flex', justifyContent: 'center', marginTop: '36px' }}
          >
            <button
              onClick={() => setStep('configure')}
              className="btn-aurora"
              style={{ fontSize: '1rem', padding: '14px 36px' }}
            >
              Begin Configuration →
            </button>
          </motion.div>
        )}
      </div>
    </div>
  )
}
