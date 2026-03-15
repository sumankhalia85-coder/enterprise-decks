'use client'
import { useState, useRef, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { useDeckStore } from '@/lib/store'
import { apiClient } from '@/lib/api'
import toast from 'react-hot-toast'

export default function BrainMode({ onComplete }: { onComplete: (brief: any) => void }) {
  const { deckType, userId, setBrainSession, setCognitiveBrief } = useDeckStore()
  const [messages, setMessages]       = useState<{role:string;content:string}[]>([])
  const [input, setInput]             = useState('')
  const [loading, setLoading]         = useState(false)
  const [sessionId, setSessionId]     = useState<string|null>(null)
  const [turnsLeft, setTurnsLeft]     = useState(4)
  const [ready, setReady]             = useState(false)
  const [brief, setBrief]             = useState<any>(null)
  const bottomRef = useRef<HTMLDivElement>(null)

  // Start session on mount
  useEffect(() => {
    startSession()
  }, [])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const startSession = async () => {
    try {
      setLoading(true)
      const result = await apiClient.startBrain(deckType, 'default')
      setSessionId(result.brain_session_id)
      setMessages([{ role: 'assistant', content: result.opening_question }])
    } catch (e) {
      toast.error('Brain Mode unavailable — check API key')
    } finally {
      setLoading(false)
    }
  }

  const sendMessage = async () => {
    if (!input.trim() || loading) return
    const msg = input.trim()
    setInput('')
    setMessages(prev => [...prev, { role: 'user', content: msg }])
    setLoading(true)

    try {
      const result = await apiClient.brainChat(sessionId || '', msg, 'default')
      setMessages(prev => [...prev, { role: 'assistant', content: result.response }])

      if (result.turns_remaining !== undefined) setTurnsLeft(result.turns_remaining)

      if (result.ready && result.cognitive_brief) {
        setBrief(result.cognitive_brief)
        setCognitiveBrief(result.cognitive_brief)
        setReady(true)
      }
    } catch (e) {
      toast.error('Response failed')
    } finally {
      setLoading(false)
    }
  }

  const handleComplete = () => {
    if (brief) onComplete(brief)
  }

  return (
    <div style={{
      width:'100%', maxWidth:'720px', margin:'0 auto',
      display:'flex', flexDirection:'column', height:'calc(100vh - 200px)',
      minHeight:'500px',
    }}>

      {/* Header */}
      <div style={{
        display:'flex', alignItems:'center', gap:'14px',
        marginBottom:'20px',
      }}>
        <div style={{
          width:'44px', height:'44px', borderRadius:'12px',
          background:'linear-gradient(135deg, rgba(123,47,190,0.3), rgba(0,212,255,0.15))',
          border:'1px solid rgba(123,47,190,0.4)',
          display:'flex', alignItems:'center', justifyContent:'center',
          fontSize:'1.3rem', animation:'float 4s ease-in-out infinite',
        }}>🧠</div>
        <div>
          <div style={{ fontFamily:'Syne,sans-serif', fontWeight:700, fontSize:'1.1rem', color:'#fff' }}>
            Deck Assistant — Brain Mode
          </div>
          <div style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.62rem', color:'rgba(123,47,190,0.8)' }}>
            {ready ? '✦ COGNITIVE BRIEF COMPLETE — READY TO GENERATE' : `STRATEGIC INTERVIEW IN PROGRESS · ${turnsLeft} EXCHANGES TO SYNTHESIS`}
          </div>
        </div>
        {!ready && (
          <div style={{ marginLeft:'auto', display:'flex', gap:'4px' }}>
            {[...Array(4)].map((_,i) => (
              <div key={i} style={{
                width:'28px', height:'3px', borderRadius:'2px',
                background: i >= turnsLeft ? 'linear-gradient(90deg,#00d4ff,#7b2fbe)' : 'rgba(255,255,255,0.1)',
                transition:'background 0.3s ease',
              }} />
            ))}
          </div>
        )}
      </div>

      {/* Messages */}
      <div style={{
        flex:1, overflowY:'auto', display:'flex', flexDirection:'column', gap:'12px',
        padding:'4px 2px', marginBottom:'16px',
      }}>
        <AnimatePresence initial={false}>
          {messages.map((msg, i) => (
            <motion.div key={i}
              initial={{ opacity:0, y:10, scale:0.98 }}
              animate={{ opacity:1, y:0, scale:1 }}
              transition={{ duration:0.3 }}
              style={{
                display:'flex',
                justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start',
              }}
            >
              {msg.role === 'assistant' && (
                <div style={{
                  width:'28px', height:'28px', borderRadius:'8px', flexShrink:0,
                  background:'rgba(123,47,190,0.2)', border:'1px solid rgba(123,47,190,0.3)',
                  display:'flex', alignItems:'center', justifyContent:'center',
                  fontSize:'0.8rem', marginRight:'10px', marginTop:'4px',
                }}>🧠</div>
              )}
              <div style={{
                maxWidth:'82%',
                background: msg.role === 'user'
                  ? 'linear-gradient(135deg, rgba(0,212,255,0.15), rgba(0,212,255,0.08))'
                  : 'rgba(10,22,40,0.8)',
                border: msg.role === 'user'
                  ? '1px solid rgba(0,212,255,0.25)'
                  : '1px solid rgba(255,255,255,0.08)',
                borderRadius: msg.role === 'user' ? '16px 4px 16px 16px' : '4px 16px 16px 16px',
                padding:'12px 16px',
              }}>
                <p style={{
                  fontFamily:'DM Sans,sans-serif', fontSize:'0.9rem',
                  color: msg.role === 'user' ? '#cadcfc' : 'rgba(255,255,255,0.85)',
                  lineHeight:1.6, margin:0,
                  whiteSpace:'pre-wrap',
                }}>
                  {msg.content}
                </p>
              </div>
            </motion.div>
          ))}
        </AnimatePresence>

        {loading && (
          <motion.div initial={{ opacity:0 }} animate={{ opacity:1 }}
            style={{ display:'flex', gap:'12px', alignItems:'center', paddingLeft:'38px' }}>
            {[0,1,2].map(i => (
              <div key={i} style={{
                width:'7px', height:'7px', borderRadius:'50%', background:'rgba(123,47,190,0.6)',
                animation:`float ${0.6 + i*0.15}s ease-in-out infinite alternate`,
              }} />
            ))}
          </motion.div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Cognitive Brief Preview */}
      {ready && brief && (
        <motion.div initial={{ opacity:0, y:16 }} animate={{ opacity:1, y:0 }}
          style={{
            background:'rgba(123,47,190,0.08)', border:'1px solid rgba(123,47,190,0.25)',
            borderRadius:'14px', padding:'18px', marginBottom:'16px',
          }}>
          <div style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.62rem', color:'#bb86fc', marginBottom:'12px', letterSpacing:'0.12em' }}>
            ✦ COGNITIVE BRIEF SYNTHESIZED
          </div>
          <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:'10px' }}>
            {[
              ['Objective', brief.narrative_objective],
              ['Decision', brief.decision_required],
              ['Tone', `${brief.emotional_tone} · ${brief.analytical_intensity} analytics`],
              ['Slides', `${brief.recommended_slides} slides · ${brief.deck_type}`],
            ].map(([k,v]) => (
              <div key={k}>
                <div style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.58rem', color:'rgba(187,134,252,0.6)', marginBottom:'3px', textTransform:'uppercase' }}>{k}</div>
                <div style={{ fontFamily:'DM Sans,sans-serif', fontSize:'0.8rem', color:'rgba(255,255,255,0.75)' }}>{v}</div>
              </div>
            ))}
          </div>
        </motion.div>
      )}

      {/* Input / CTA */}
      {ready ? (
        <button onClick={handleComplete} className="btn-aurora"
          style={{ width:'100%', justifyContent:'center', padding:'16px', fontSize:'1rem', fontFamily:'Syne,sans-serif', fontWeight:800 }}>
          ✦ Generate Presentation from Brief →
        </button>
      ) : (
        <div style={{ display:'flex', gap:'10px' }}>
          <input
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && !e.shiftKey && sendMessage()}
            placeholder="Answer the question above…"
            disabled={loading}
            className="input-glass"
            style={{ flex:1, padding:'12px 16px', fontSize:'0.9rem' }}
          />
          <button onClick={sendMessage} disabled={loading || !input.trim()}
            className="btn-aurora" style={{ padding:'12px 20px', flexShrink:0 }}>
            →
          </button>
        </div>
      )}
    </div>
  )
}
