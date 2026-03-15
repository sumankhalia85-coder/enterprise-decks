'use client'
import { useState, useCallback } from 'react'
import { useDropzone } from 'react-dropzone'
import { useDeckStore } from '@/lib/store'
import { apiClient } from '@/lib/api'
import { motion, AnimatePresence } from 'framer-motion'
import toast from 'react-hot-toast'
import BrainMode from './BrainMode'

const THEMES = ['Corporate Clean','Executive Dark','Consulting Minimal','Futuristic','Investor Pitch']
const TONES  = ['Professional','Executive','Analytical','Visionary','Conversational','Data-Driven']
const THEME_COLORS: Record<string,[string,string,string]> = {
  'Corporate Clean':    ['#1B4F8A','#F4A623','#FFFFFF'],
  'Executive Dark':     ['#1E2761','#7EC8E3','#0D1117'],
  'Consulting Minimal': ['#2C3E50','#E74C3C','#FAFAFA'],
  'Futuristic':         ['#00D4FF','#7B2FBE','#050B1A'],
  'Investor Pitch':     ['#034078','#00B4D8','#FFFFFF'],
}

type Tab = 'configure' | 'brain'

export default function StepConfigure() {
  const {
    deckType, userPrompt, setUserPrompt, theme, setTheme, tone, setTone,
    visualDensity, setVisualDensity, brandProfileId, setBrandProfileId,
    brandData, setBrandData, setBrandSchemaId,
    enableImages, setEnableImages,
    enableAiImages, setEnableAiImages,
    setStep, setCognitiveBrief, addUploadedAssets,
  } = useDeckStore()

  const [activeTab, setActiveTab]   = useState<Tab>('configure')
  const [brandUploading, setBrandUploading] = useState(false)
  const [assetUploading, setAssetUploading] = useState(false)
  const [assetStats, setAssetStats] = useState<any>(null)
  const [dataFiles, setDataFiles]   = useState<File[]>([])

  // Brand upload
  const onBrandDrop = useCallback(async (files: File[]) => {
    if (!files.length) return
    setBrandUploading(true)
    try {
      const ext = files[0].name.split('.').pop()?.toLowerCase()
      const result = ext === 'pptx' ? await apiClient.uploadPptxBrand(files[0]) : await apiClient.uploadPdfBrand(files[0])
      if (result.profile_id) {
        setBrandProfileId(result.profile_id)
        setBrandSchemaId(result.brand_schema_id || result.profile_id)
        setBrandData(result.brand_data)
        const conf = Math.round((result.confidence || 0) * 100)
        toast.success(`Brand extracted — ${conf}% confidence`)
      }
    } catch { toast.error('Brand upload failed') }
    finally { setBrandUploading(false) }
  }, [setBrandProfileId, setBrandSchemaId, setBrandData])

  // Asset doc upload
  const onAssetDrop = useCallback(async (files: File[]) => {
    if (!files.length) return
    setAssetUploading(true)
    try {
      const result = await apiClient.uploadAssetDoc(files[0])
      setAssetStats(result)
      addUploadedAssets(result)
      toast.success(`Extracted ${result.assets_extracted} assets (${result.images} images, ${result.charts} charts)`)
    } catch { toast.error('Asset extraction failed') }
    finally { setAssetUploading(false) }
  }, [addUploadedAssets])

  // Source files
  const { getRootProps: sRoot, getInputProps: sInput, isDragActive: sDrag } = useDropzone({
    onDrop: files => { setDataFiles(p => [...p, ...files]) },
    multiple: true,
  })
  const { getRootProps: bRoot, getInputProps: bInput, isDragActive: bDrag } = useDropzone({
    onDrop: onBrandDrop,
    accept: { 'application/pdf': ['.pdf'], 'application/vnd.openxmlformats-officedocument.presentationml.presentation': ['.pptx'] },
    maxFiles: 1,
  })
  const { getRootProps: aRoot, getInputProps: aInput, isDragActive: aDrag } = useDropzone({
    onDrop: onAssetDrop,
    accept: { 'application/pdf': ['.pdf'], 'application/vnd.openxmlformats-officedocument.presentationml.presentation': ['.pptx'] },
    maxFiles: 1,
  })

  const handleBrainComplete = (brief: any) => {
    setCognitiveBrief(brief)
    if (brief.user_prompt) setUserPrompt(brief.user_prompt)
    if (brief.deck_type) { /* already set */ }
    toast.success('Cognitive Brief applied!')
    setStep('clarify')
  }

  const card = {
    background:'rgba(10,22,40,0.7)', backdropFilter:'blur(20px)',
    border:'1px solid rgba(0,212,255,0.12)', borderRadius:'16px', padding:'22px',
  }
  const label = {
    fontFamily:'JetBrains Mono,monospace', fontSize:'0.6rem',
    letterSpacing:'0.15em', textTransform:'uppercase' as const,
    color:'#00d4ff', display:'block', marginBottom:'12px',
  }

  return (
    <div style={{
      minHeight:'calc(100vh - 72px)', display:'flex', flexDirection:'column',
      alignItems:'center', padding:'40px 24px', position:'relative', zIndex:10,
    }}>
      <motion.div initial={{ opacity:0, y:20 }} animate={{ opacity:1, y:0 }}
        style={{ width:'100%', maxWidth:'1000px' }}>

        {/* Header with tabs */}
        <div style={{ marginBottom:'28px' }}>
          <div style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.62rem', color:'#00d4ff', letterSpacing:'0.15em', textTransform:'uppercase', marginBottom:'8px' }}>Step 2 of 5</div>
          <div style={{ display:'flex', alignItems:'flex-end', justifyContent:'space-between' }}>
            <h2 style={{ fontFamily:'Syne,sans-serif', fontWeight:800, fontSize:'2.2rem', color:'#fff', lineHeight:1.1 }}>
              Configure{' '}
              <span style={{ background:'linear-gradient(135deg,#00d4ff,#7b2fbe)', WebkitBackgroundClip:'text', WebkitTextFillColor:'transparent', backgroundClip:'text' }}>
                {deckType}
              </span>
            </h2>
            {/* Mode toggle */}
            <div style={{ display:'flex', gap:'8px', paddingBottom:'4px' }}>
              {(['configure','brain'] as Tab[]).map(tab => (
                <button key={tab} onClick={() => setActiveTab(tab)} style={{
                  padding:'8px 16px', borderRadius:'10px', cursor:'pointer',
                  border: activeTab===tab ? '1px solid rgba(123,47,190,0.5)' : '1px solid rgba(255,255,255,0.1)',
                  background: activeTab===tab ? 'rgba(123,47,190,0.15)' : 'transparent',
                  color: activeTab===tab ? '#bb86fc' : 'rgba(255,255,255,0.4)',
                  fontFamily:'JetBrains Mono,monospace', fontSize:'0.68rem',
                  letterSpacing:'0.08em', textTransform:'uppercase', transition:'all 0.2s',
                }}>
                  {tab === 'brain' ? '🧠 Brain Mode' : '⚙ Configure'}
                </button>
              ))}
            </div>
          </div>
        </div>

        <AnimatePresence mode="wait">
          {activeTab === 'brain' ? (
            <motion.div key="brain" initial={{ opacity:0, x:20 }} animate={{ opacity:1, x:0 }} exit={{ opacity:0, x:-20 }}>
              <BrainMode onComplete={handleBrainComplete} />
            </motion.div>
          ) : (
            <motion.div key="config" initial={{ opacity:0, x:-20 }} animate={{ opacity:1, x:0 }} exit={{ opacity:0, x:20 }}>

              <div style={{ display:'grid', gridTemplateColumns:'1fr 340px', gap:'18px' }}>
                {/* LEFT col */}
                <div style={{ display:'flex', flexDirection:'column', gap:'16px' }}>

                  {/* Prompt */}
                  <div style={card}>
                    <span style={label}>Describe Your Presentation</span>
                    <textarea value={userPrompt} onChange={e => setUserPrompt(e.target.value)}
                      placeholder="E.g., Q4 2024 board review showing revenue performance, strategic priorities for 2025, key risks and path to $200M ARR..."
                      rows={6} className="input-glass"
                      style={{ padding:'14px', fontSize:'0.9rem', lineHeight:1.6, resize:'none' }}
                    />
                    <div style={{ display:'flex', justifyContent:'space-between', marginTop:'8px' }}>
                      <span style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.62rem', color:'rgba(255,255,255,0.2)' }}>{userPrompt.length} chars</span>
                      <span style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.62rem', color:'rgba(255,255,255,0.2)' }}>Or use 🧠 Brain Mode above</span>
                    </div>
                  </div>

                  {/* Source files */}
                  <div style={card}>
                    <span style={label}>Source Data Files (Optional)</span>
                    <div {...sRoot()} style={{
                      border:`2px dashed ${sDrag?'#00d4ff':'rgba(255,255,255,0.1)'}`,
                      borderRadius:'12px', padding:'24px', textAlign:'center',
                      background: sDrag?'rgba(0,212,255,0.04)':'transparent', cursor:'pointer',
                      transition:'all 0.3s',
                    }}>
                      <input {...sInput()} />
                      <div style={{ fontSize:'1.6rem', color:'rgba(255,255,255,0.2)', marginBottom:'6px' }}>⊕</div>
                      <p style={{ fontSize:'0.82rem', color:'rgba(255,255,255,0.4)' }}>PDF, Excel, CSV, Images</p>
                    </div>
                    {dataFiles.length > 0 && (
                      <div style={{ display:'flex', flexWrap:'wrap', gap:'6px', marginTop:'10px' }}>
                        {dataFiles.map((f,i) => <span key={i} className="badge badge-aurora">{f.name.slice(0,22)}</span>)}
                      </div>
                    )}
                  </div>

                  {/* Cognitive Asset doc */}
                  <div style={card}>
                    <span style={label}>Cognitive Asset Extraction</span>
                    <p style={{ fontFamily:'DM Sans,sans-serif', fontSize:'0.8rem', color:'rgba(255,255,255,0.35)', marginBottom:'12px' }}>
                      Upload a PDF/PPTX — images, charts & tables are extracted and reused in your deck automatically.
                    </p>
                    <div {...aRoot()} style={{
                      border:`2px dashed ${aDrag?'#7b2fbe':'rgba(123,47,190,0.2)'}`,
                      borderRadius:'12px', padding:'20px', textAlign:'center',
                      background: aDrag?'rgba(123,47,190,0.06)':'transparent', cursor:'pointer',
                      transition:'all 0.3s',
                    }}>
                      <input {...aInput()} />
                      {assetUploading
                        ? <p style={{ fontSize:'0.8rem', color:'#bb86fc', fontFamily:'JetBrains Mono,monospace' }}>Extracting assets…</p>
                        : <><div style={{ fontSize:'1.4rem', color:'rgba(123,47,190,0.4)', marginBottom:'6px' }}>◈</div>
                           <p style={{ fontSize:'0.8rem', color:'rgba(255,255,255,0.3)' }}>Drop PDF or PPTX to extract assets</p></>
                      }
                    </div>
                    {assetStats && (
                      <div style={{ display:'flex', gap:'10px', marginTop:'10px' }}>
                        {[['Images', assetStats.images, '#00d4ff'], ['Charts', assetStats.charts, '#7b2fbe'], ['Tables', assetStats.tables, '#F4A623']].map(([k,v,c]) => (
                          <div key={String(k)} style={{ flex:1, textAlign:'center', padding:'10px', borderRadius:'10px', background:`${c}11`, border:`1px solid ${c}33` }}>
                            <div style={{ fontFamily:'Syne,sans-serif', fontWeight:800, fontSize:'1.3rem', color:String(c) }}>{String(v)}</div>
                            <div style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.58rem', color:'rgba(255,255,255,0.3)', textTransform:'uppercase' }}>{String(k)}</div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>

                {/* RIGHT col */}
                <div style={{ display:'flex', flexDirection:'column', gap:'16px' }}>

                  {/* Theme */}
                  <div style={card}>
                    <span style={label}>Theme</span>
                    {THEMES.map(t => {
                      const cols = THEME_COLORS[t]||['#1B4F8A','#F4A623','#FFF']
                      const active = theme===t
                      return (
                        <button key={t} onClick={()=>setTheme(t)} style={{
                          display:'flex', alignItems:'center', gap:'10px',
                          width:'100%', padding:'9px 12px', borderRadius:'10px', marginBottom:'5px',
                          border: active?'1px solid #00d4ff':'1px solid rgba(255,255,255,0.07)',
                          background: active?'rgba(0,212,255,0.08)':'transparent',
                          cursor:'pointer', transition:'all 0.2s',
                        }}>
                          <div style={{ display:'flex', gap:'3px' }}>
                            {cols.map((c,i)=><div key={i} style={{ width:'12px', height:'12px', borderRadius:'50%', background:c, border:'1px solid rgba(255,255,255,0.15)' }} />)}
                          </div>
                          <span style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.68rem', color:active?'#00d4ff':'rgba(255,255,255,0.45)', flex:1, textAlign:'left' }}>{t}</span>
                          {active && <span style={{ color:'#00d4ff', fontSize:'0.7rem' }}>✓</span>}
                        </button>
                      )
                    })}
                  </div>

                  {/* Tone */}
                  <div style={card}>
                    <span style={label}>Narrative Tone</span>
                    <div style={{ display:'flex', flexWrap:'wrap', gap:'7px' }}>
                      {TONES.map(t => (
                        <button key={t} onClick={()=>setTone(t)} style={{
                          padding:'6px 12px', borderRadius:'8px', cursor:'pointer',
                          border: tone===t?'1px solid #00d4ff':'1px solid rgba(255,255,255,0.1)',
                          background: tone===t?'rgba(0,212,255,0.1)':'transparent',
                          color: tone===t?'#00d4ff':'rgba(255,255,255,0.4)',
                          fontFamily:'JetBrains Mono,monospace', fontSize:'0.67rem', transition:'all 0.2s',
                        }}>{t}</button>
                      ))}
                    </div>
                  </div>

                  {/* Images toggle */}
                  <div style={card}>
                    <span style={label}>Visual Intelligence</span>
                    {/* Stock images toggle */}
                    <button onClick={() => setEnableImages(!enableImages)} style={{
                      display:'flex', alignItems:'center', gap:'12px', width:'100%',
                      padding:'11px 12px', borderRadius:'10px', cursor:'pointer', marginBottom:'8px',
                      border: enableImages?'1px solid rgba(0,212,255,0.35)':'1px solid rgba(255,255,255,0.08)',
                      background: enableImages?'rgba(0,212,255,0.07)':'rgba(255,255,255,0.02)',
                      transition:'all 0.2s',
                    }}>
                      <div style={{
                        width:'36px', height:'20px', borderRadius:'10px', flexShrink:0,
                        background: enableImages?'#00d4ff':'rgba(255,255,255,0.15)',
                        position:'relative', transition:'background 0.3s',
                      }}>
                        <div style={{
                          position:'absolute', top:'2px',
                          left: enableImages?'18px':'2px',
                          width:'16px', height:'16px', borderRadius:'50%',
                          background:'#fff', transition:'left 0.25s',
                        }} />
                      </div>
                      <div style={{ textAlign:'left' }}>
                        <div style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.68rem', color: enableImages?'#00d4ff':'rgba(255,255,255,0.4)' }}>
                          Stock Images (Unsplash / Pexels)
                        </div>
                        <div style={{ fontFamily:'DM Sans,sans-serif', fontSize:'0.68rem', color:'rgba(255,255,255,0.22)', marginTop:'1px' }}>
                          Set UNSPLASH_ACCESS_KEY or PEXELS_API_KEY in .env
                        </div>
                      </div>
                    </button>
                    {/* AI image toggle */}
                    <button onClick={() => setEnableAiImages(!enableAiImages)} style={{
                      display:'flex', alignItems:'center', gap:'12px', width:'100%',
                      padding:'11px 12px', borderRadius:'10px', cursor:'pointer',
                      border: enableAiImages?'1px solid rgba(123,47,190,0.45)':'1px solid rgba(255,255,255,0.08)',
                      background: enableAiImages?'rgba(123,47,190,0.1)':'rgba(255,255,255,0.02)',
                      transition:'all 0.2s',
                    }}>
                      <div style={{
                        width:'36px', height:'20px', borderRadius:'10px', flexShrink:0,
                        background: enableAiImages?'#7b2fbe':'rgba(255,255,255,0.15)',
                        position:'relative', transition:'background 0.3s',
                      }}>
                        <div style={{
                          position:'absolute', top:'2px',
                          left: enableAiImages?'18px':'2px',
                          width:'16px', height:'16px', borderRadius:'50%',
                          background:'#fff', transition:'left 0.25s',
                        }} />
                      </div>
                      <div style={{ textAlign:'left' }}>
                        <div style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.68rem', color: enableAiImages?'#bb86fc':'rgba(255,255,255,0.4)' }}>
                          DALL-E 3 AI Images (cover / section slides)
                        </div>
                        <div style={{ fontFamily:'DM Sans,sans-serif', fontSize:'0.68rem', color:'rgba(255,255,255,0.22)', marginTop:'1px' }}>
                          Uses your OPENAI_API_KEY — ~$0.04/image
                        </div>
                      </div>
                    </button>
                  </div>

                  {/* Brand */}
                  <div style={card}>
                    <span style={label}>Brand Intelligence</span>
                    {brandProfileId ? (
                      <div>
                        <div style={{ display:'flex', alignItems:'center', gap:'8px', marginBottom:'10px' }}>
                          <div style={{ width:'7px', height:'7px', borderRadius:'50%', background:'#00d4ff', boxShadow:'0 0 8px #00d4ff' }} />
                          <span style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.68rem', color:'#00d4ff' }}>Brand Schema Active</span>
                          {brandData?.confidence && (
                            <span className="badge badge-aurora" style={{ marginLeft:'auto', fontSize:'0.58rem' }}>
                              {Math.round(brandData.confidence*100)}% conf
                            </span>
                          )}
                        </div>
                        {brandData && (
                          <div style={{ display:'flex', gap:'6px', marginBottom:'10px' }}>
                            {['primary','secondary','accent'].map(k => brandData[k] && (
                              <div key={k} title={`#${brandData[k]}`} style={{
                                width:'22px', height:'22px', borderRadius:'50%',
                                background:`#${brandData[k]}`, border:'2px solid rgba(255,255,255,0.2)',
                              }} />
                            ))}
                            {brandData.heading_font && (
                              <span style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.65rem', color:'rgba(255,255,255,0.4)', marginLeft:'6px', alignSelf:'center' }}>
                                {brandData.heading_font}
                              </span>
                            )}
                          </div>
                        )}
                        <button onClick={()=>{ setBrandProfileId(null); setBrandData(null); setBrandSchemaId(null) }}
                          style={{ fontFamily:'JetBrains Mono,monospace', fontSize:'0.62rem', color:'rgba(255,107,107,0.7)', background:'none', border:'none', cursor:'pointer' }}>
                          ✕ Clear Brand
                        </button>
                      </div>
                    ) : (
                      <div {...bRoot()} style={{
                        border:`2px dashed ${bDrag?'#00d4ff':'rgba(255,255,255,0.1)'}`,
                        borderRadius:'12px', padding:'20px', textAlign:'center',
                        cursor:'pointer', transition:'all 0.3s',
                        background: bDrag?'rgba(0,212,255,0.04)':'transparent',
                      }}>
                        <input {...bInput()} />
                        {brandUploading
                          ? <p style={{ fontSize:'0.8rem', color:'rgba(0,212,255,0.7)', fontFamily:'JetBrains Mono,monospace' }}>Extracting brand schema…</p>
                          : <><div style={{ fontSize:'1.4rem', color:'rgba(255,255,255,0.2)', marginBottom:'6px' }}>◈</div>
                             <p style={{ fontSize:'0.78rem', color:'rgba(255,255,255,0.35)' }}>Drop Brand PDF or PPTX</p>
                             <p style={{ fontSize:'0.65rem', color:'rgba(255,255,255,0.2)', marginTop:'4px', fontFamily:'JetBrains Mono,monospace' }}>Colors · Fonts · Logo · Layout</p></>
                        }
                      </div>
                    )}
                  </div>
                </div>
              </div>

              {/* Nav */}
              <div style={{ display:'flex', justifyContent:'space-between', marginTop:'28px' }}>
                <button onClick={()=>setStep('entry')} className="btn-glass">← Back</button>
                <button onClick={()=>setStep('clarify')} disabled={!userPrompt.trim()} className="btn-aurora" style={{ fontSize:'0.95rem', padding:'12px 32px' }}>
                  Next: Clarify →
                </button>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </motion.div>
    </div>
  )
}
