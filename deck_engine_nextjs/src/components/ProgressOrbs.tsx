'use client'
import { useDeckStore, Step } from '@/lib/store'

const STEPS: { id: Step; label: string; icon: string }[] = [
  { id: 'entry',     label: 'Entry',     icon: '◈' },
  { id: 'configure', label: 'Config',    icon: '⊕' },
  { id: 'clarify',   label: 'Clarify',   icon: '◎' },
  { id: 'preview',   label: 'Preview',   icon: '◉' },
  { id: 'export',    label: 'Export',    icon: '✦' },
]
const ORDER: Step[] = ['entry', 'configure', 'clarify', 'preview', 'export']

export default function ProgressOrbs() {
  const { step } = useDeckStore()
  const currentIdx = ORDER.indexOf(step)

  return (
    <div style={{ display: 'flex', alignItems: 'center', width: '100%' }}>
      {STEPS.map((s, i) => {
        const isCompleted = i < currentIdx
        const isActive = i === currentIdx

        return (
          <div key={s.id} style={{ display: 'flex', alignItems: 'center', flex: i < STEPS.length - 1 ? 1 : 'none' }}>
            {/* Orb + label */}
            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '5px', flexShrink: 0 }}>
              <div className={`progress-orb ${isActive ? 'active' : isCompleted ? 'completed' : 'pending'}`}>
                {isCompleted ? (
                  <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
                    <path d="M3 8l3.5 3.5L13 5" stroke="#00d4ff" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                  </svg>
                ) : (
                  <span style={{ fontSize: '1rem' }}>{s.icon}</span>
                )}
                {/* Pulse ring */}
                {isActive && (
                  <div style={{
                    position: 'absolute', inset: '-4px',
                    borderRadius: '50%',
                    border: '1px solid rgba(0,212,255,0.4)',
                    animation: 'pulse-ring 2s ease-out infinite',
                  }} />
                )}
              </div>
              <span style={{
                fontFamily: 'JetBrains Mono, monospace',
                fontSize: '0.55rem',
                letterSpacing: '0.1em',
                textTransform: 'uppercase',
                color: isActive ? '#00d4ff' : isCompleted ? 'rgba(0,212,255,0.5)' : 'rgba(255,255,255,0.2)',
                transition: 'color 0.3s ease',
                whiteSpace: 'nowrap',
              }}>
                {s.label}
              </span>
            </div>

            {/* Connector line */}
            {i < STEPS.length - 1 && (
              <div style={{
                flex: 1,
                height: '1px',
                margin: '0 6px',
                marginBottom: '16px',
                background: i < currentIdx
                  ? 'linear-gradient(90deg, rgba(0,212,255,0.5), rgba(0,212,255,0.2))'
                  : 'rgba(255,255,255,0.06)',
                position: 'relative',
                overflow: 'hidden',
              }}>
                {i < currentIdx && (
                  <div style={{
                    position: 'absolute', top: 0, left: '-100%',
                    width: '60%', height: '100%',
                    background: 'linear-gradient(90deg, transparent, #00d4ff, transparent)',
                    animation: 'shimmer 2s linear infinite',
                  }} />
                )}
              </div>
            )}
          </div>
        )
      })}
    </div>
  )
}
