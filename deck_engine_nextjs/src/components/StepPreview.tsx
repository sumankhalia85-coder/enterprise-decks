'use client'
import { useState } from 'react'
import { useDeckStore } from '@/lib/store'
import { apiClient } from '@/lib/api'
import { motion, AnimatePresence } from 'framer-motion'
import toast from 'react-hot-toast'

const TYPE_META: Record<string, { icon: string; color: string; label: string }> = {
  cover:           { icon: '◈', color: '#1B4F8A', label: 'COVER'   },
  kpi:             { icon: '◆', color: '#059669', label: 'KPI'     },
  chart:           { icon: '⟁', color: '#7C3AED', label: 'CHART'   },
  two_column:      { icon: '⊞', color: '#D97706', label: '2-COL'   },
  section_divider: { icon: '—', color: '#DC2626', label: 'SECTION' },
  bullets:         { icon: '≡', color: '#4B6BFB', label: 'CONTENT' },
  closing:         { icon: '✦', color: '#1B4F8A', label: 'CLOSING' },
}

export default function StepPreview() {
  const {
    deckJson, updateSlide, deleteSlide,
    selectedSlide, setSelectedSlide,
    theme, sessionId, brandProfileId, brandSchemaId,
    enableImages, enableAiImages, userId,
    setDeckJson, setStep, setPptxPath,
    deckType, userPrompt, audience, tone, visualDensity,
  } = useDeckStore()

  const [regenInstr, setRegenInstr]     = useState('')
  const [regenLoading, setRegenLoading] = useState(false)
  const [buildLoading, setBuildLoading] = useState(false)
  const [regenAll, setRegenAll]         = useState(false)

  if (!deckJson) return (
    <div style={{ minHeight:'100vh', display:'flex', alignItems:'center', justifyContent:'center' }}>
      <p style={{ color:'rgba(255,255,255,0.3)', fontFamily:'DM Sans,sans-serif' }}>No deck yet — go back to generate one.</p>
    </div>
  )

  const slides = deckJson.slides || []
  const slide  = slides[selectedSlide] || {}
  const meta   = TYPE_META[slide.type] || TYPE_META.bullets

  const doRegenSlide = async () => {
    setRegenLoading(true)
    try {
      const updated = await apiClient.regenerateSlide({ slide_data: slide, instruction: regenInstr || 'Improve this slide', theme })
      if (updated && Object.keys(updated).length) { updateSlide(selectedSlide, updated); toast.success('Slide regenerated!'); setRegenInstr('') }
    } catch { toast.error('Regen failed') }
    finally { setRegenLoading(false) }
  }

  const doRegenAll = async () => {
    setRegenAll(true)
    try {
      toast.loading('Rebuilding narrative…', { id: 'ra' })
      const deck = await apiClient.generateDeck({ deck_type: deckType, user_prompt: userPrompt, audience, tone, visual_density: visualDensity.toLowerCase(), session_id: sessionId, brand_profile_id: brandProfileId })
      toast.dismiss('ra')
      if (deck?.slides?.length) { setDeckJson(deck); toast.success('Deck rebuilt!') }
    } catch { toast.dismiss('ra'); toast.error('Failed') }
    finally { setRegenAll(false) }
  }

  const doBuild = async () => {
    setBuildLoading(true)
    try {
      toast.loading('Building PPTX…', { id: 'build' })
      const result = await apiClient.buildPptx({
        deck_json:        deckJson,
        theme,
        session_id:       sessionId || '',
        brand_profile_id: brandProfileId,
        brand_schema_id:  brandSchemaId,
        enable_images:    enableImages,
        enable_ai_images: enableAiImages,
        deck_type:        deckType,
        user_id:          userId,
      })
      toast.dismiss('build')
      if (result.file_path) { setPptxPath(result.file_path); setStep('export'); toast.success('Presentation ready!') }
    } catch { toast.dismiss('build'); toast.error('Build failed') }
    finally { setBuildLoading(false) }
  }

  const Spinner = ({ size = 16, color = '#020408' }: { size?: number; color?: string }) => (
    <div style={{
      width: size, height: size,
      border: `2px solid rgba(255,255,255,0.15)`,
      borderTop: `2px solid ${color}`,
      borderRadius: '50%',
      animation: 'spin-slow 0.7s linear infinite',
      flexShrink: 0,
    }} />
  )

  return (
    <div style={{ display:'flex', flexDirection:'column', height:'100vh', background:'#020408', overflow:'hidden' }}>

      {/* ── TOP BAR ── */}
      <div style={{
        background:'rgba(6,13,26,0.95)', backdropFilter:'blur(24px)',
        borderBottom:'1px solid rgba(0,212,255,0.12)',
        padding:'0 24px',
        height:'64px',
        display:'flex', alignItems:'center', justifyContent:'space-between',
        flexShrink: 0, gap: '16px',
      }}>
        {/* Left: logo + title */}
        <div style={{ display:'flex', alignItems:'center', gap:'16px', minWidth:0 }}>
          <div style={{
            display:'flex', alignItems:'center', gap:'8px', flexShrink:0,
            padding:'6px 12px', borderRadius:'8px',
            background:'rgba(0,212,255,0.08)', border:'1px solid rgba(0,212,255,0.2)',
          }}>
            <span style={{ color:'#00d4ff', fontSize:'0.9rem' }}>✦</span>
            <span style={{ fontFamily:'Syne,sans-serif', fontWeight:700, fontSize:'0.9rem', color:'#fff' }}>
              Deck<span style={{ background:'linear-gradient(135deg,#00d4ff,#7b2fbe)', WebkitBackgroundClip:'text', WebkitTextFillColor:'transparent', backgroundClip:'text' }}>Engine</span>
            </span>
          </div>
          <div style={{ minWidth:0 }}>
            <div style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.6rem', color:'#00d4ff', letterSpacing:'0.1em', textTransform:'uppercase', marginBottom:'2px' }}>
              Step 4 of 5 — Preview & Edit
            </div>
            <div style={{ fontFamily:'Syne,sans-serif', fontWeight:700, fontSize:'1rem', color:'#fff', overflow:'hidden', textOverflow:'ellipsis', whiteSpace:'nowrap', maxWidth:'340px' }}>
              {deckJson.title || 'Your Presentation'}
            </div>
          </div>
        </div>

        {/* Center: badges */}
        <div style={{ display:'flex', alignItems:'center', gap:'8px', flexShrink:0 }}>
          <span className="badge badge-aurora">{slides.length} slides</span>
          <span className="badge badge-plasma">{theme}</span>
        </div>

        {/* Right: actions */}
        <div style={{ display:'flex', alignItems:'center', gap:'10px', flexShrink:0 }}>
          <button onClick={doRegenAll} disabled={regenAll} className="btn-glass"
            style={{ padding:'8px 16px', fontSize:'0.8rem', gap:'6px' }}>
            {regenAll ? <Spinner size={13} color="#cadcfc" /> : '↺'} Regen All
          </button>
          <button onClick={doBuild} disabled={buildLoading} className="btn-aurora"
            style={{ padding:'8px 20px', fontSize:'0.85rem', gap:'8px' }}>
            {buildLoading ? <Spinner size={14} /> : '✦'} Build PPTX
          </button>
        </div>
      </div>

      {/* ── BODY: sidebar + editor ── */}
      <div style={{ display:'flex', flex:1, overflow:'hidden' }}>

        {/* ── SLIDE NAVIGATOR ── */}
        <div style={{
          width:'260px', flexShrink:0,
          background:'rgba(2,4,8,0.8)',
          borderRight:'1px solid rgba(0,212,255,0.08)',
          overflowY:'auto', padding:'12px 10px',
          display:'flex', flexDirection:'column', gap:'4px',
        }}>
          <div style={{
            fontFamily:'JetBrains Mono,monospace', fontSize:'0.6rem',
            color:'rgba(255,255,255,0.25)', letterSpacing:'0.1em',
            textTransform:'uppercase', padding:'4px 6px 10px',
          }}>
            {slides.length} Slides
          </div>

          {slides.map((s: any, i: number) => {
            const m = TYPE_META[s.type] || TYPE_META.bullets
            const active = i === selectedSlide
            return (
              <button key={i} onClick={() => setSelectedSlide(i)}
                style={{
                  display:'flex', alignItems:'center', gap:'10px',
                  padding:'10px 10px', borderRadius:'10px', width:'100%', textAlign:'left',
                  background: active ? 'rgba(0,212,255,0.08)' : 'transparent',
                  border: active ? '1px solid rgba(0,212,255,0.3)' : '1px solid transparent',
                  cursor:'pointer', transition:'all 0.2s ease',
                  boxShadow: active ? '-2px 0 0 #00d4ff' : 'none',
                }}
              >
                {/* Number */}
                <div style={{
                  width:'22px', height:'22px', borderRadius:'6px',
                  background: active ? m.color + '44' : 'rgba(255,255,255,0.04)',
                  display:'flex', alignItems:'center', justifyContent:'center',
                  fontFamily:'JetBrains Mono,monospace', fontSize:'0.6rem', flexShrink:0,
                  color: active ? m.color : 'rgba(255,255,255,0.25)',
                }}>
                  {String(i+1).padStart(2,'0')}
                </div>
                {/* Info */}
                <div style={{ minWidth:0, flex:1 }}>
                  <div style={{
                    display:'inline-block', padding:'1px 6px', borderRadius:'4px', marginBottom:'3px',
                    background: m.color + '22', fontSize:'0.55rem',
                    fontFamily:'JetBrains Mono,monospace', letterSpacing:'0.05em',
                    color: m.color, textTransform:'uppercase',
                  }}>{m.label}</div>
                  <div style={{
                    fontFamily:'DM Sans,sans-serif', fontSize:'0.78rem',
                    color: active ? '#fff' : 'rgba(255,255,255,0.55)',
                    overflow:'hidden', textOverflow:'ellipsis', whiteSpace:'nowrap',
                    lineHeight:1.3,
                  }}>{s.title || `Slide ${i+1}`}</div>
                </div>
              </button>
            )
          })}
        </div>

        {/* ── EDITOR PANEL ── */}
        <div style={{ flex:1, overflowY:'auto', padding:'28px 32px', background:'rgba(4,8,18,0.5)' }}>
          <AnimatePresence mode="wait">
            <motion.div key={selectedSlide}
              initial={{ opacity:0, y:10 }} animate={{ opacity:1, y:0 }} exit={{ opacity:0, y:-10 }}
              transition={{ duration:0.25 }}
            >
              {/* Slide type header */}
              <div style={{ display:'flex', alignItems:'center', gap:'12px', marginBottom:'24px' }}>
                <div style={{
                  width:'40px', height:'40px', borderRadius:'10px',
                  background: meta.color + '22', border:`1px solid ${meta.color}44`,
                  display:'flex', alignItems:'center', justifyContent:'center',
                  fontSize:'1.1rem', color: meta.color,
                }}>{meta.icon}</div>
                <div>
                  <div style={{
                    display:'inline-block', padding:'2px 10px', borderRadius:'6px',
                    background: meta.color + '22', border:`1px solid ${meta.color}44`,
                    fontFamily:'JetBrains Mono,monospace', fontSize:'0.65rem',
                    color: meta.color, textTransform:'uppercase', letterSpacing:'0.05em',
                    marginBottom:'3px',
                  }}>{meta.label}</div>
                  <div style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.65rem', color:'rgba(255,255,255,0.25)' }}>
                    Slide {selectedSlide+1} of {slides.length}
                  </div>
                </div>
                <button onClick={() => { deleteSlide(selectedSlide); toast.success('Deleted') }}
                  style={{
                    marginLeft:'auto', padding:'6px 14px', borderRadius:'8px',
                    border:'1px solid rgba(255,107,107,0.2)', background:'transparent',
                    color:'rgba(255,107,107,0.6)', fontFamily:'JetBrains Mono,monospace',
                    fontSize:'0.68rem', cursor:'pointer', transition:'all 0.2s',
                  }}>✕ Delete</button>
              </div>

              {/* Title */}
              <Section label="Title">
                <input value={slide.title || ''} onChange={e => updateSlide(selectedSlide, { title: e.target.value })}
                  className="input-glass" style={{ padding:'12px 16px', fontSize:'1rem', fontFamily:'Syne,sans-serif', fontWeight:600 }} />
              </Section>

              {/* BULLETS */}
              {slide.type === 'bullets' && (
                <Section label="Bullet Points">
                  {slide.body !== undefined && (
                    <input value={slide.body} onChange={e => updateSlide(selectedSlide, { body: e.target.value })}
                      placeholder="Intro sentence…" className="input-glass" style={{ padding:'10px 14px', fontSize:'0.875rem', marginBottom:'10px' }} />
                  )}
                  <div style={{ display:'flex', flexDirection:'column', gap:'8px' }}>
                    {(slide.bullets || []).map((b: string, bi: number) => (
                      <div key={bi} style={{ display:'flex', alignItems:'center', gap:'8px' }}>
                        <span style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.65rem', color:'rgba(0,212,255,0.5)', flexShrink:0, width:'20px', textAlign:'right' }}>{String(bi+1).padStart(2,'0')}</span>
                        <input value={b} onChange={e => { const bullets=[...(slide.bullets||[])]; bullets[bi]=e.target.value; updateSlide(selectedSlide,{bullets}) }}
                          className="input-glass" style={{ padding:'10px 14px', fontSize:'0.875rem', flex:1 }} />
                        <button onClick={() => { const bullets=(slide.bullets||[]).filter((_:any,i:number)=>i!==bi); updateSlide(selectedSlide,{bullets}) }}
                          style={{ background:'none', border:'none', color:'rgba(255,255,255,0.2)', cursor:'pointer', fontSize:'1rem', padding:'4px 8px' }}>✕</button>
                      </div>
                    ))}
                    <button onClick={() => { const bullets=[...(slide.bullets||[]),'New point']; updateSlide(selectedSlide,{bullets}) }}
                      style={{ alignSelf:'flex-start', marginTop:'4px', padding:'6px 14px', borderRadius:'8px', border:'1px dashed rgba(0,212,255,0.25)', background:'transparent', color:'rgba(0,212,255,0.5)', fontFamily:'JetBrains Mono,monospace', fontSize:'0.68rem', cursor:'pointer' }}>
                      + Add bullet
                    </button>
                  </div>
                </Section>
              )}

              {/* KPI */}
              {slide.type === 'kpi' && slide.stats && (
                <Section label="KPI Stats">
                  <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:'12px' }}>
                    {slide.stats.map((stat: any, si: number) => (
                      <div key={si} className="kpi-orb" style={{ padding:'16px' }}>
                        <input value={stat.value} onChange={e => { const stats=[...slide.stats]; stats[si]={...stats[si],value:e.target.value}; updateSlide(selectedSlide,{stats}) }}
                          style={{ background:'none', border:'none', outline:'none', width:'100%', textAlign:'center', fontFamily:'Syne,sans-serif', fontWeight:800, fontSize:'1.6rem', color:'#00d4ff', textShadow:'0 0 15px rgba(0,212,255,0.6)', cursor:'text' }} />
                        <input value={stat.label} onChange={e => { const stats=[...slide.stats]; stats[si]={...stats[si],label:e.target.value}; updateSlide(selectedSlide,{stats}) }}
                          style={{ background:'none', border:'none', outline:'none', width:'100%', textAlign:'center', fontFamily:'JetBrains Mono,monospace', fontSize:'0.65rem', color:'rgba(255,255,255,0.4)', marginTop:'4px', cursor:'text' }} />
                      </div>
                    ))}
                  </div>
                </Section>
              )}

              {/* CHART */}
              {slide.type === 'chart' && (
                <Section label="Chart">
                  {slide.chart_config && (
                    <div style={{ display:'flex', alignItems:'center', gap:'10px', marginBottom:'12px', padding:'12px 14px', borderRadius:'10px', background:'rgba(123,47,190,0.08)', border:'1px solid rgba(123,47,190,0.2)' }}>
                      <span className="badge badge-plasma">{(slide.chart_config.type||'').toUpperCase()}</span>
                      <span style={{ fontFamily:'DM Sans,sans-serif', fontSize:'0.85rem', color:'rgba(255,255,255,0.5)' }}>{slide.chart_config.title}</span>
                    </div>
                  )}
                  <div style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.65rem', color:'rgba(0,212,255,0.5)', marginBottom:'10px' }}>INSIGHT</div>
                  <input value={slide.insight||''} onChange={e => updateSlide(selectedSlide,{insight:e.target.value})}
                    placeholder="Key takeaway from this chart…"
                    className="input-glass" style={{ padding:'10px 14px', fontSize:'0.875rem' }} />
                  <p style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.62rem', color:'rgba(255,255,255,0.2)', marginTop:'10px' }}>
                    ✦ Chart renders as native editable PPT chart
                  </p>
                </Section>
              )}

              {/* TWO COLUMN */}
              {slide.type === 'two_column' && (
                <Section label="Two-Column Content">
                  <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:'16px' }}>
                    {(['left_column','right_column'] as const).map(col => (
                      <div key={col}>
                        <div style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.6rem', color:'rgba(0,212,255,0.5)', marginBottom:'8px', textTransform:'uppercase', letterSpacing:'0.1em' }}>
                          {col==='left_column'?'Left':'Right'} Column
                        </div>
                        <input value={slide[col]?.header||''} onChange={e => updateSlide(selectedSlide,{[col]:{...slide[col],header:e.target.value}})}
                          placeholder="Column header…" className="input-glass" style={{ padding:'8px 12px', fontSize:'0.875rem', marginBottom:'8px', fontWeight:600 }} />
                        {(slide[col]?.bullets||[]).map((b:string,bi:number)=>(
                          <input key={bi} value={b} onChange={e => { const bullets=[...(slide[col]?.bullets||[])]; bullets[bi]=e.target.value; updateSlide(selectedSlide,{[col]:{...slide[col],bullets}}) }}
                            className="input-glass" style={{ padding:'7px 12px', fontSize:'0.8rem', marginBottom:'6px' }} />
                        ))}
                      </div>
                    ))}
                  </div>
                </Section>
              )}

              {/* SECTION DIVIDER */}
              {slide.type === 'section_divider' && (
                <Section label="Section Details">
                  <input value={slide.subtitle||''} onChange={e => updateSlide(selectedSlide,{subtitle:e.target.value})}
                    placeholder="Section subtitle…" className="input-glass" style={{ padding:'10px 14px', fontSize:'0.875rem' }} />
                </Section>
              )}

              {/* CLOSING */}
              {slide.type === 'closing' && (
                <Section label="Contact Info">
                  <input value={slide.contact||''} onChange={e => updateSlide(selectedSlide,{contact:e.target.value})}
                    placeholder="email@company.com | www.company.com" className="input-glass" style={{ padding:'10px 14px', fontSize:'0.875rem' }} />
                </Section>
              )}

              {/* COVER */}
              {slide.type === 'cover' && (
                <Section label="Cover Details">
                  <input value={slide.subtitle||''} onChange={e => updateSlide(selectedSlide,{subtitle:e.target.value})}
                    placeholder="Subtitle…" className="input-glass" style={{ padding:'10px 14px', fontSize:'0.875rem', marginBottom:'8px' }} />
                  <input value={slide.meta||''} onChange={e => updateSlide(selectedSlide,{meta:e.target.value})}
                    placeholder="Date / Company…" className="input-glass" style={{ padding:'10px 14px', fontSize:'0.875rem', marginBottom:'8px' }} />
                  <input value={slide.right_content||''} onChange={e => updateSlide(selectedSlide,{right_content:e.target.value})}
                    placeholder="Teaser text on right panel…" className="input-glass" style={{ padding:'10px 14px', fontSize:'0.875rem' }} />
                </Section>
              )}

              {/* AI REGEN */}
              <Section label="AI Slide Regeneration">
                <div style={{ display:'flex', gap:'10px' }}>
                  <input value={regenInstr} onChange={e=>setRegenInstr(e.target.value)}
                    placeholder="E.g. 'Make more data-focused', 'Add competitive context'…"
                    className="input-glass" style={{ padding:'10px 14px', fontSize:'0.875rem', flex:1 }}
                    onKeyDown={e => e.key==='Enter' && doRegenSlide()}
                  />
                  <button onClick={doRegenSlide} disabled={regenLoading}
                    className="btn-glass" style={{ padding:'10px 18px', fontSize:'0.85rem', gap:'6px', flexShrink:0 }}>
                    {regenLoading ? <Spinner size={13} color="#cadcfc" /> : '↺'} Regen
                  </button>
                </div>
              </Section>

            </motion.div>
          </AnimatePresence>
        </div>
      </div>

      {/* ── BOTTOM BAR ── */}
      <div style={{
        background:'rgba(6,13,26,0.95)', backdropFilter:'blur(24px)',
        borderTop:'1px solid rgba(0,212,255,0.1)',
        padding:'12px 24px',
        display:'flex', alignItems:'center', justifyContent:'space-between',
        flexShrink:0,
      }}>
        <button onClick={() => setStep('clarify')} className="btn-glass" style={{ padding:'10px 20px', fontSize:'0.85rem' }}>
          ← Back
        </button>
        <div style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.65rem', color:'rgba(255,255,255,0.2)' }}>
          Edit slides • then build your PPTX
        </div>
        <button onClick={doBuild} disabled={buildLoading} className="btn-aurora" style={{ padding:'10px 28px', fontSize:'0.9rem', gap:'8px' }}>
          {buildLoading ? <><Spinner size={15}/> Building…</> : <>✦ Build & Export →</>}
        </button>
      </div>
    </div>
  )
}

function Section({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div style={{ marginBottom:'20px' }}>
      <div style={{
        fontFamily:'JetBrains Mono,monospace', fontSize:'0.6rem',
        color:'#00d4ff', letterSpacing:'0.15em', textTransform:'uppercase',
        marginBottom:'10px',
      }}>{label}</div>
      <div style={{
        background:'rgba(10,22,40,0.6)', backdropFilter:'blur(16px)',
        border:'1px solid rgba(0,212,255,0.1)', borderRadius:'12px', padding:'16px',
      }}>{children}</div>
    </div>
  )
}

function Spinner({ size=16, color='#020408' }: { size?:number; color?:string }) {
  return (
    <div style={{
      width:size, height:size,
      border:`2px solid rgba(255,255,255,0.15)`,
      borderTop:`2px solid ${color}`,
      borderRadius:'50%',
      animation:'spin-slow 0.7s linear infinite',
      flexShrink:0,
    }} />
  )
}
