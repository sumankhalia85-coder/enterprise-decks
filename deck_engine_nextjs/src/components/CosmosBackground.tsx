'use client'

export default function CosmosBackground() {
  return (
    <div style={{
      position: 'fixed',
      inset: 0,
      overflow: 'hidden',
      pointerEvents: 'none',
      zIndex: 0,
    }}>
      {/* Base */}
      <div style={{
        position: 'absolute', inset: 0,
        background: 'radial-gradient(ellipse at 20% 50%, #060d1a 0%, #020408 100%)',
      }} />

      {/* Nebula orbs */}
      <div style={{
        position: 'absolute',
        width: '700px', height: '700px',
        borderRadius: '50%',
        background: 'radial-gradient(circle, rgba(0,212,255,0.07) 0%, transparent 70%)',
        top: '-150px', left: '-150px',
        animation: 'orbDrift 18s ease-in-out infinite',
      }} />
      <div style={{
        position: 'absolute',
        width: '500px', height: '500px',
        borderRadius: '50%',
        background: 'radial-gradient(circle, rgba(123,47,190,0.09) 0%, transparent 70%)',
        top: '30%', right: '-100px',
        animation: 'orbDrift 22s ease-in-out infinite',
        animationDelay: '-7s',
      }} />
      <div style={{
        position: 'absolute',
        width: '400px', height: '400px',
        borderRadius: '50%',
        background: 'radial-gradient(circle, rgba(0,212,255,0.05) 0%, transparent 70%)',
        bottom: '-80px', left: '35%',
        animation: 'orbDrift 15s ease-in-out infinite',
        animationDelay: '-12s',
      }} />
      <div style={{
        position: 'absolute',
        width: '250px', height: '250px',
        borderRadius: '50%',
        background: 'radial-gradient(circle, rgba(255,107,107,0.05) 0%, transparent 70%)',
        top: '55%', left: '65%',
        animation: 'orbDrift 20s ease-in-out infinite',
        animationDelay: '-4s',
      }} />

      {/* Grid */}
      <div style={{
        position: 'absolute', inset: 0,
        backgroundImage: `
          linear-gradient(rgba(0,212,255,0.025) 1px, transparent 1px),
          linear-gradient(90deg, rgba(0,212,255,0.025) 1px, transparent 1px)
        `,
        backgroundSize: '80px 80px',
        maskImage: 'radial-gradient(ellipse at center, rgba(0,0,0,0.4) 0%, transparent 75%)',
        WebkitMaskImage: 'radial-gradient(ellipse at center, rgba(0,0,0,0.4) 0%, transparent 75%)',
      }} />

      {/* Vignette */}
      <div style={{
        position: 'absolute', inset: 0,
        background: 'radial-gradient(ellipse at center, transparent 35%, rgba(2,4,8,0.85) 100%)',
      }} />
    </div>
  )
}
