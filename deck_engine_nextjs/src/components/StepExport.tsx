'use client'
import { useState } from 'react'
import { useDeckStore } from '@/lib/store'
import { apiClient } from '@/lib/api'
import { motion } from 'framer-motion'
import toast from 'react-hot-toast'

const THEMES = ['Corporate Clean','Executive Dark','Consulting Minimal','Futuristic','Investor Pitch']
const THEME_COLORS: Record<string,[string,string,string]> = {
  'Corporate Clean':    ['#1B4F8A','#F4A623','#FFFFFF'],
  'Executive Dark':     ['#1E2761','#7EC8E3','#0D1117'],
  'Consulting Minimal': ['#2C3E50','#E74C3C','#FAFAFA'],
  'Futuristic':         ['#00D4FF','#7B2FBE','#050B1A'],
  'Investor Pitch':     ['#034078','#00B4D8','#FFFFFF'],
}

function Spinner({ size=16, color='#020408' }: { size?:number; color?:string }) {
  return <div style={{ width:size, height:size, border:`2px solid rgba(255,255,255,0.15)`, borderTop:`2px solid ${color}`, borderRadius:'50%', animation:'spin-slow 0.7s linear infinite', flexShrink:0 }} />
}

export default function StepExport() {
  const { deckJson, pptxPath, theme, setTheme, setPptxPath, sessionId, brandProfileId, setStep, reset } = useDeckStore()
  const [rebuilding, setRebuilding] = useState(false)
  const [downloading, setDownloading] = useState(false)

  const slides = deckJson?.slides || []
  const chartCount = slides.filter((s:any) => s.type==='chart').length
  const kpiSlide = slides.find((s:any) => s.type==='kpi')

  const handleDownload = async () => {
    if (!pptxPath) { toast.error('No file built yet — build first'); return }
    setDownloading(true)
    try {
      await apiClient.downloadPptx(pptxPath)
      toast.success('Download started!')
    } catch { toast.error('Download failed — check backend') }
    finally { setDownloading(false) }
  }

  const handleRebuild = async () => {
    setRebuilding(true)
    try {
      toast.loading('Rebuilding…', { id: 'rb' })
      const result = await apiClient.buildPptx({ deck_json: deckJson, theme, session_id: sessionId||'', brand_profile_id: brandProfileId })
      toast.dismiss('rb')
      if (result.file_path) { setPptxPath(result.file_path); toast.success('Rebuilt with new theme!') }
    } catch { toast.dismiss('rb'); toast.error('Rebuild failed') }
    finally { setRebuilding(false) }
  }

  const stats = [
    { value: String(slides.length), label: 'Total Slides', icon: '◈', color: '#00d4ff' },
    { value: String(chartCount),    label: 'Chart Slides', icon: '⟁', color: '#7b2fbe' },
    { value: '16:9',                label: 'Aspect Ratio', icon: '⊡', color: '#059669' },
    { value: theme.split(' ')[0],   label: 'Theme',        icon: '◆', color: '#D97706' },
  ]

  return (
    <div style={{ minHeight:'calc(100vh - 72px)', display:'flex', flexDirection:'column', alignItems:'center', justifyContent:'center', padding:'48px 24px', position:'relative', zIndex:10 }}>
      <motion.div initial={{ opacity:0, y:24 }} animate={{ opacity:1, y:0 }} style={{ width:'100%', maxWidth:'900px' }}>

        {/* SUCCESS HERO */}
        <motion.div initial={{ opacity:0, scale:0.97 }} animate={{ opacity:1, scale:1 }}
          style={{
            background:'rgba(10,22,40,0.7)', backdropFilter:'blur(24px)',
            border:'1px solid rgba(0,212,255,0.25)', borderRadius:'24px',
            padding:'48px 40px', textAlign:'center', marginBottom:'24px',
            position:'relative', overflow:'hidden',
          }}>
          {/* Glow bg */}
          <div style={{ position:'absolute', inset:0, background:'radial-gradient(ellipse at 50% 0%, rgba(0,212,255,0.07) 0%, transparent 60%)', pointerEvents:'none' }} />

          <div style={{ fontSize:'3rem', marginBottom:'16px', animation:'float 5s ease-in-out infinite' }}>✦</div>
          <h1 style={{ fontFamily:'Syne,sans-serif', fontWeight:800, fontSize:'clamp(2rem,5vw,3rem)', background:'linear-gradient(135deg,#00d4ff,#7b2fbe)', WebkitBackgroundClip:'text', WebkitTextFillColor:'transparent', backgroundClip:'text', marginBottom:'10px' }}>
            Presentation Ready
          </h1>
          <p style={{ fontFamily:'DM Sans,sans-serif', color:'rgba(255,255,255,0.4)', fontSize:'1.05rem', marginBottom:'32px' }}>
            Your deck has been built. Download below or switch themes.
          </p>

          {/* KPI highlight */}
          {kpiSlide?.stats && (
            <div style={{ display:'flex', justifyContent:'center', gap:'40px', flexWrap:'wrap' }}>
              {kpiSlide.stats.slice(0,4).map((stat:any, i:number) => (
                <div key={i} style={{ textAlign:'center' }}>
                  <div style={{ fontFamily:'Syne,sans-serif', fontWeight:800, fontSize:'1.6rem', color:'#00d4ff', textShadow:'0 0 15px rgba(0,212,255,0.6)' }}>{stat.value}</div>
                  <div style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.6rem', color:'rgba(255,255,255,0.3)', marginTop:'4px', textTransform:'uppercase', letterSpacing:'0.1em' }}>{stat.label}</div>
                </div>
              ))}
            </div>
          )}
        </motion.div>

        {/* STATS ROW */}
        <div style={{ display:'grid', gridTemplateColumns:'repeat(4,1fr)', gap:'12px', marginBottom:'24px' }}>
          {stats.map((s,i) => (
            <motion.div key={s.label} initial={{ opacity:0, y:16 }} animate={{ opacity:1, y:0 }} transition={{ delay:i*0.07 }}
              style={{
                background:'rgba(10,22,40,0.6)', backdropFilter:'blur(16px)',
                border:`1px solid ${s.color}22`, borderRadius:'16px', padding:'20px',
                textAlign:'center', position:'relative', overflow:'hidden',
              }}>
              <div style={{ fontSize:'1.4rem', color:s.color+'88', marginBottom:'8px' }}>{s.icon}</div>
              <div style={{ fontFamily:'Syne,sans-serif', fontWeight:800, fontSize:'1.5rem', color:s.color }}>{s.value}</div>
              <div style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.6rem', color:'rgba(255,255,255,0.3)', marginTop:'4px', textTransform:'uppercase', letterSpacing:'0.08em' }}>{s.label}</div>
            </motion.div>
          ))}
        </div>

        {/* MAIN ACTIONS */}
        <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:'20px', marginBottom:'24px' }}>

          {/* Download card */}
          <div style={{ background:'rgba(10,22,40,0.7)', backdropFilter:'blur(20px)', border:'1px solid rgba(0,212,255,0.12)', borderRadius:'20px', padding:'28px' }}>
            <div style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.6rem', color:'#00d4ff', letterSpacing:'0.15em', textTransform:'uppercase', marginBottom:'20px' }}>Download</div>
            <button onClick={handleDownload} disabled={downloading||!pptxPath}
              style={{
                width:'100%', padding:'16px', borderRadius:'14px',
                background: (!pptxPath||downloading) ? 'rgba(0,212,255,0.1)' : 'linear-gradient(135deg,#00d4ff,#0099bb)',
                border: (!pptxPath||downloading) ? '1px solid rgba(0,212,255,0.3)' : 'none',
                color: (!pptxPath||downloading) ? '#00d4ff' : '#020408',
                fontFamily:'Syne,sans-serif', fontWeight:800, fontSize:'1rem',
                cursor: downloading||!pptxPath ? 'not-allowed' : 'pointer',
                display:'flex', alignItems:'center', justifyContent:'center', gap:'10px',
                boxShadow: pptxPath&&!downloading ? '0 0 30px rgba(0,212,255,0.3)' : 'none',
                transition:'all 0.3s ease', marginBottom:'12px',
              }}>
              {downloading ? <><Spinner size={16} color="#00d4ff" /> Downloading…</> : <>⬇ Download PPTX (Editable)</>}
            </button>
            <p style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.62rem', color:'rgba(255,255,255,0.2)', textAlign:'center' }}>
              PDF export requires LibreOffice on your system
            </p>
          </div>

          {/* Theme switcher */}
          <div style={{ background:'rgba(10,22,40,0.7)', backdropFilter:'blur(20px)', border:'1px solid rgba(0,212,255,0.12)', borderRadius:'20px', padding:'28px' }}>
            <div style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.6rem', color:'#00d4ff', letterSpacing:'0.15em', textTransform:'uppercase', marginBottom:'16px' }}>Rebuild with New Theme</div>
            <div style={{ display:'flex', flexDirection:'column', gap:'6px', marginBottom:'16px' }}>
              {THEMES.map(t => {
                const cols = THEME_COLORS[t]||['#1B4F8A','#F4A623','#FFF']
                const active = theme===t
                return (
                  <button key={t} onClick={()=>setTheme(t)} style={{
                    display:'flex', alignItems:'center', gap:'10px', padding:'9px 12px', borderRadius:'10px',
                    border: active ? '1px solid #00d4ff' : '1px solid rgba(255,255,255,0.07)',
                    background: active ? 'rgba(0,212,255,0.1)' : 'transparent',
                    cursor:'pointer', transition:'all 0.2s ease',
                  }}>
                    <div style={{ display:'flex', gap:'3px' }}>
                      {cols.map((c,i)=><div key={i} style={{ width:'12px', height:'12px', borderRadius:'50%', background:c, border:'1px solid rgba(255,255,255,0.15)' }} />)}
                    </div>
                    <span style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.68rem', color: active?'#00d4ff':'rgba(255,255,255,0.45)', flex:1, textAlign:'left' }}>{t}</span>
                    {active && <span style={{ color:'#00d4ff', fontSize:'0.7rem' }}>✓</span>}
                  </button>
                )
              })}
            </div>
            <button onClick={handleRebuild} disabled={rebuilding}
              className="btn-glass" style={{ width:'100%', justifyContent:'center', padding:'10px', fontSize:'0.85rem' }}>
              {rebuilding ? <><Spinner size={13} color="#cadcfc" /> Rebuilding…</> : <>↺ Rebuild with Theme</>}
            </button>
          </div>
        </div>

        {/* SLIDE OUTLINE */}
        <div style={{ background:'rgba(10,22,40,0.6)', backdropFilter:'blur(16px)', border:'1px solid rgba(0,212,255,0.1)', borderRadius:'20px', padding:'24px', marginBottom:'24px' }}>
          <div style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.6rem', color:'#00d4ff', letterSpacing:'0.15em', textTransform:'uppercase', marginBottom:'16px' }}>Slide Outline</div>
          <div style={{ display:'flex', flexDirection:'column', gap:'0' }}>
            {slides.map((s:any, i:number) => {
              const icons: Record<string,string> = { cover:'◈', kpi:'◆', chart:'⟁', two_column:'⊞', section_divider:'—', bullets:'≡', closing:'✦' }
              const cols: Record<string,string> = { cover:'#1B4F8A', kpi:'#059669', chart:'#7C3AED', two_column:'#D97706', section_divider:'#DC2626', bullets:'#4B6BFB', closing:'#1B4F8A' }
              return (
                <div key={i} style={{ display:'flex', alignItems:'center', gap:'14px', padding:'10px 0', borderBottom: i<slides.length-1 ? '1px solid rgba(255,255,255,0.04)' : 'none' }}>
                  <span style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.62rem', color:'rgba(255,255,255,0.2)', width:'24px', flexShrink:0 }}>{String(i+1).padStart(2,'0')}</span>
                  <span style={{ color: cols[s.type]||'#4B6BFB', fontSize:'0.9rem', flexShrink:0 }}>{icons[s.type]||'◎'}</span>
                  <span style={{ fontFamily:'DM Sans,sans-serif', fontSize:'0.85rem', color:'rgba(255,255,255,0.65)', flex:1, overflow:'hidden', textOverflow:'ellipsis', whiteSpace:'nowrap' }}>{s.title||`Slide ${i+1}`}</span>
                  <span className="badge badge-aurora" style={{ fontSize:'0.55rem', padding:'2px 7px', flexShrink:0 }}>{s.type}</span>
                </div>
              )
            })}
          </div>
        </div>

        {/* BOTTOM NAV */}
        <div style={{ display:'flex', alignItems:'center', justifyContent:'space-between' }}>
          <button onClick={()=>setStep('preview')} className="btn-glass" style={{ padding:'10px 24px' }}>← Back to Edit</button>
          <button onClick={reset}
            style={{ padding:'10px 24px', borderRadius:'12px', border:'1px solid rgba(255,107,107,0.2)', background:'transparent', color:'rgba(255,107,107,0.6)', fontFamily:'JetBrains Mono,monospace', fontSize:'0.75rem', cursor:'pointer', transition:'all 0.2s' }}>
            ✦ Create New Deck
          </button>
        </div>

      </motion.div>
    </div>
  )
}
