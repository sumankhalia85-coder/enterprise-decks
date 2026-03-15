'use client'
import { useState, useEffect } from 'react'
import { useDeckStore } from '@/lib/store'
import { apiClient } from '@/lib/api'
import { motion, AnimatePresence } from 'framer-motion'
import toast from 'react-hot-toast'

const DEFAULT_QUESTIONS = [
  {
    id: 'audience',
    question: 'Who is the primary audience?',
    icon: '◈',
    options: ['C-Suite Executives','Board of Directors','Investors / VC','Sales Team','Technical Team','All Hands'],
  },
  {
    id: 'objective',
    question: 'What is the primary objective?',
    icon: '⟁',
    options: ['Get executive approval','Win investment / funding','Drive sales','Share findings','Inform stakeholders'],
  },
  {
    id: 'complexity',
    question: 'How many slides do you need?',
    icon: '◎',
    options: ['Concise (5–8 slides)','Standard (10–12 slides)','Comprehensive (14+ slides)'],
  },
]

export default function StepClarify() {
  const {
    deckType, userPrompt, theme, tone, visualDensity, brandProfileId,
    clarificationAnswers, setClarificationAnswers, setAudience,
    setSessionId, setDeckJson, setStep,
  } = useDeckStore()

  const [questions, setQuestions]       = useState<any[]>([])
  const [loading, setLoading]           = useState(true)
  const [generating, setGenerating]     = useState(false)
  const [additionalCtx, setAdditionalCtx] = useState('')

  useEffect(() => {
    apiClient.getClarification({ deck_type: deckType, user_prompt: userPrompt })
      .then(r => setQuestions(r.questions?.length ? r.questions : DEFAULT_QUESTIONS))
      .catch(() => setQuestions(DEFAULT_QUESTIONS))
      .finally(() => setLoading(false))
  }, [])

  const answer = (id: string, val: string) => {
    setClarificationAnswers({ ...clarificationAnswers, [id]: val })
    if (id === 'audience') setAudience(val)
  }

  const allAnswered = questions.every(q => clarificationAnswers[q.id])

  const handleGenerate = async () => {
    setGenerating(true)
    try {
      const session = await apiClient.createSession({
        deck_type: deckType, user_prompt: userPrompt,
        tone, theme, visual_density: visualDensity.toLowerCase(),
        audience: clarificationAnswers.audience || 'Business Executives',
      })
      if (session.session_id) setSessionId(session.session_id)

      const ctx = [
        additionalCtx,
        clarificationAnswers.complexity ? `Complexity: ${clarificationAnswers.complexity}` : '',
      ].filter(Boolean).join('. ')

      toast.loading('AI is crafting your narrative…', { id: 'gen' })

      const deck = await apiClient.generateDeck({
        deck_type: deckType,
        user_prompt: userPrompt,
        audience:   clarificationAnswers.audience || 'Business Executives',
        tone,
        objective:  clarificationAnswers.objective || 'Inform stakeholders',
        visual_density: visualDensity.toLowerCase(),
        context:    ctx,
        session_id: session.session_id,
        brand_profile_id: brandProfileId,
      })

      toast.dismiss('gen')
      if (deck?.slides?.length) {
        setDeckJson(deck)
        setStep('preview')
        toast.success(`${deck.slides.length} slides generated!`)
      } else {
        toast.error('Generation failed — check your OpenAI API key')
      }
    } catch (e: any) {
      toast.dismiss('gen')
      toast.error(e?.message || 'Generation failed')
    } finally {
      setGenerating(false)
    }
  }

  return (
    <div style={{
      minHeight: 'calc(100vh - 72px)',
      display: 'flex', flexDirection: 'column',
      alignItems: 'center', justifyContent: 'center',
      padding: '48px 24px', position: 'relative', zIndex: 10,
    }}>
      <motion.div
        initial={{ opacity: 0, y: 24 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6, ease: [0.16,1,0.3,1] }}
        style={{ width: '100%', maxWidth: '720px' }}
      >

        {/* Header */}
        <div style={{ textAlign: 'center', marginBottom: '48px' }}>
          <div style={{
            fontFamily: 'JetBrains Mono, monospace', fontSize: '0.65rem',
            letterSpacing: '0.2em', textTransform: 'uppercase',
            color: '#00d4ff', marginBottom: '16px',
          }}>Step 3 of 5</div>

          <h2 style={{
            fontFamily: 'Syne, sans-serif', fontWeight: 800,
            fontSize: 'clamp(2rem, 5vw, 3rem)', color: '#fff',
            lineHeight: 1.1, marginBottom: '12px',
          }}>
            Cognitive{' '}
            <span style={{
              background: 'linear-gradient(135deg,#00d4ff,#7b2fbe)',
              WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent', backgroundClip: 'text',
            }}>Clarification</span>
          </h2>
          <p style={{ fontFamily: 'DM Sans, sans-serif', color: 'rgba(255,255,255,0.4)', fontSize: '1rem' }}>
            Help us calibrate the AI for maximum precision
          </p>
        </div>

        {/* Questions */}
        {loading ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            {[1,2,3].map(i => (
              <div key={i} className="shimmer-bg" style={{
                height: '120px', borderRadius: '16px',
                border: '1px solid rgba(0,212,255,0.08)',
              }} />
            ))}
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            {questions.map((q, qi) => {
              const answered = clarificationAnswers[q.id]
              return (
                <motion.div
                  key={q.id}
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: qi * 0.1, duration: 0.5 }}
                  style={{
                    background: answered
                      ? 'rgba(0,212,255,0.05)'
                      : 'rgba(10,22,40,0.7)',
                    backdropFilter: 'blur(20px)',
                    border: answered
                      ? '1px solid rgba(0,212,255,0.25)'
                      : '1px solid rgba(0,212,255,0.1)',
                    borderRadius: '16px',
                    padding: '24px',
                    transition: 'all 0.3s ease',
                  }}
                >
                  {/* Question header */}
                  <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '18px' }}>
                    <div style={{
                      width: '32px', height: '32px', borderRadius: '50%',
                      background: answered ? 'rgba(0,212,255,0.2)' : 'rgba(255,255,255,0.04)',
                      border: answered ? '1px solid rgba(0,212,255,0.4)' : '1px solid rgba(255,255,255,0.1)',
                      display: 'flex', alignItems: 'center', justifyContent: 'center',
                      fontSize: '0.8rem',
                      color: answered ? '#00d4ff' : 'rgba(255,255,255,0.3)',
                      fontFamily: 'JetBrains Mono, monospace',
                      flexShrink: 0,
                      transition: 'all 0.3s ease',
                    }}>
                      {answered ? '✓' : String(qi + 1).padStart(2,'0')}
                    </div>
                    <h3 style={{
                      fontFamily: 'Syne, sans-serif', fontWeight: 700,
                      fontSize: '1.05rem',
                      color: answered ? '#fff' : 'rgba(255,255,255,0.8)',
                    }}>{q.question}</h3>
                  </div>

                  {/* Options */}
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', paddingLeft: '44px' }}>
                    {q.options.map((opt: string) => {
                      const sel = clarificationAnswers[q.id] === opt
                      return (
                        <button
                          key={opt}
                          onClick={() => answer(q.id, opt)}
                          style={{
                            padding: '8px 16px',
                            borderRadius: '10px',
                            border: sel
                              ? '1px solid #00d4ff'
                              : '1px solid rgba(255,255,255,0.1)',
                            background: sel
                              ? 'rgba(0,212,255,0.15)'
                              : 'rgba(255,255,255,0.03)',
                            color: sel ? '#00d4ff' : 'rgba(255,255,255,0.5)',
                            fontFamily: 'DM Sans, sans-serif',
                            fontSize: '0.85rem',
                            cursor: 'pointer',
                            transition: 'all 0.2s ease',
                            boxShadow: sel ? '0 0 12px rgba(0,212,255,0.2)' : 'none',
                          }}
                        >
                          {sel && <span style={{ marginRight: '6px', fontSize: '0.75rem' }}>✦</span>}
                          {opt}
                        </button>
                      )
                    })}
                  </div>
                </motion.div>
              )
            })}

            {/* Additional context */}
            <motion.div
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: questions.length * 0.1 + 0.1 }}
              style={{
                background: 'rgba(10,22,40,0.7)', backdropFilter: 'blur(20px)',
                border: '1px solid rgba(255,255,255,0.07)',
                borderRadius: '16px', padding: '24px',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '16px' }}>
                <div style={{
                  width: '32px', height: '32px', borderRadius: '50%',
                  border: '1px solid rgba(255,255,255,0.1)',
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  color: 'rgba(255,255,255,0.3)', fontSize: '1rem',
                }}>+</div>
                <h3 style={{ fontFamily: 'Syne, sans-serif', fontWeight: 600, fontSize: '1rem', color: 'rgba(255,255,255,0.6)' }}>
                  Any additional context? <span style={{ color: 'rgba(255,255,255,0.25)', fontWeight: 400 }}>(optional)</span>
                </h3>
              </div>
              <textarea
                value={additionalCtx}
                onChange={e => setAdditionalCtx(e.target.value)}
                placeholder="E.g., Focus on APAC markets, include 3-year projections, emphasize cost efficiency, highlight partnership opportunities..."
                rows={3}
                className="input-glass"
                style={{ padding: '12px 14px', fontSize: '0.875rem', resize: 'none', marginLeft: '44px', width: 'calc(100% - 44px)' }}
              />
            </motion.div>
          </div>
        )}

        {/* Progress indicator */}
        {!loading && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.5 }}
            style={{
              display: 'flex', alignItems: 'center', gap: '8px',
              margin: '24px 0', justifyContent: 'center',
            }}
          >
            {questions.map((q, i) => (
              <div key={q.id} style={{
                height: '3px', flex: 1, maxWidth: '80px',
                borderRadius: '2px',
                background: clarificationAnswers[q.id]
                  ? 'linear-gradient(90deg, #00d4ff, #7b2fbe)'
                  : 'rgba(255,255,255,0.08)',
                transition: 'background 0.4s ease',
              }} />
            ))}
          </motion.div>
        )}

        {/* Navigation */}
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.6 }}
          style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: '8px' }}
        >
          <button
            onClick={() => setStep('configure')}
            className="btn-glass"
            style={{ minWidth: '120px' }}
          >
            ← Back
          </button>

          <button
            onClick={handleGenerate}
            disabled={generating || loading}
            style={{
              background: generating
                ? 'rgba(0,212,255,0.2)'
                : 'linear-gradient(135deg, #00d4ff, #0099bb)',
              color: generating ? '#00d4ff' : '#020408',
              fontFamily: 'Syne, sans-serif', fontWeight: 800,
              fontSize: '1rem',
              border: generating ? '1px solid rgba(0,212,255,0.4)' : 'none',
              borderRadius: '14px',
              padding: '16px 40px',
              cursor: generating ? 'not-allowed' : 'pointer',
              transition: 'all 0.3s ease',
              display: 'flex', alignItems: 'center', gap: '12px',
              boxShadow: generating ? 'none' : '0 0 30px rgba(0,212,255,0.35), 0 8px 24px rgba(0,0,0,0.3)',
              minWidth: '220px', justifyContent: 'center',
            }}
          >
            {generating ? (
              <>
                <div style={{
                  width: '18px', height: '18px',
                  border: '2px solid rgba(0,212,255,0.3)',
                  borderTop: '2px solid #00d4ff',
                  borderRadius: '50%',
                  animation: 'spin-slow 0.8s linear infinite',
                }} />
                Generating…
              </>
            ) : (
              <>
                <span style={{ fontSize: '1.2rem' }}>✦</span>
                Generate Presentation
              </>
            )}
          </button>
        </motion.div>

        {/* Helper hint */}
        {!allAnswered && !loading && (
          <motion.p
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.8 }}
            style={{
              textAlign: 'center', marginTop: '16px',
              fontFamily: 'JetBrains Mono, monospace',
              fontSize: '0.65rem', color: 'rgba(255,255,255,0.2)',
              letterSpacing: '0.05em',
            }}
          >
            Answer all questions above or click Generate to proceed with defaults
          </motion.p>
        )}
      </motion.div>
    </div>
  )
}
