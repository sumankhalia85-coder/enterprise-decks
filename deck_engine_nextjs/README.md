# 🎯 Deck Engine — Next.js Frontend Setup

Futuristic glassmorphism UI with cosmos background, animated orbs, and custom cursor.

## File Structure

```
deck_engine_nextjs/
├── src/
│   ├── app/
│   │   ├── globals.css        ← Full design system (glassmorphism, animations)
│   │   ├── layout.tsx         ← Root layout with toast provider
│   │   └── page.tsx           ← Main page orchestrator
│   ├── components/
│   │   ├── CosmosBackground.tsx  ← Animated nebula / star field
│   │   ├── CustomCursor.tsx      ← Glowing aurora cursor
│   │   ├── ProgressOrbs.tsx      ← Step indicator orbs
│   │   ├── StepEntry.tsx         ← Deck type selection
│   │   ├── StepConfigure.tsx     ← Prompt, theme, brand upload
│   │   ├── StepClarify.tsx       ← AI clarification questions
│   │   ├── StepPreview.tsx       ← Slide editor + navigator
│   │   └── StepExport.tsx        ← Download + theme switcher
│   └── lib/
│       ├── api.ts             ← Axios API client
│       └── store.ts           ← Zustand global state
├── .env.local                 ← API base URL
├── package.json
├── tailwind.config.js
└── next.config.js
```

---

## Quick Start

### Prerequisites
- Node.js 18+ installed
- Backend running on port 8000

### 1. Navigate to frontend folder
```powershell
cd C:\Users\Khalia\enterprise-decks\deck_engine_nextjs
```

### 2. Install dependencies
```powershell
npm install
```

### 3. Start dev server
```powershell
npm run dev
```

Open **http://localhost:3000** 🚀

---

## Running Everything Together

**Terminal 1 — Python Backend:**
```powershell
cd C:\Users\Khalia\enterprise-decks
venv\Scripts\activate
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

**Terminal 2 — Next.js Frontend:**
```powershell
cd C:\Users\Khalia\enterprise-decks\deck_engine_nextjs
npm run dev
```

Open **http://localhost:3000** (NOT 8501 anymore)

---

## Design System

### Colors
| Token | Value | Use |
|-------|-------|-----|
| `--aurora` | `#00d4ff` | Primary accent, CTAs, active states |
| `--plasma` | `#7b2fbe` | Secondary accent, chart badges |
| `--nova` | `#ff6b6b` | Danger, delete actions |
| `--void` | `#020408` | Deep background |
| `--cosmos` | `#060d1a` | Card backgrounds |
| `--ice` | `#cadcfc` | Muted text |

### CSS Classes
- `.glass-card` — Glassmorphism card with hover + selected states
- `.btn-aurora` — Primary CTA button with shimmer effect
- `.btn-glass` — Secondary glass button
- `.badge-aurora` / `.badge-plasma` — Status badges
- `.gradient-text` — Aurora→Plasma gradient text
- `.neon-aurora` — Glowing aurora text
- `.kpi-orb` — KPI stat display box
- `.progress-orb` — Step indicator orb
- `.input-glass` — Dark glass input field

---

## What Changed from Streamlit

| Feature | Streamlit (old) | Next.js (new) |
|---------|-----------------|---------------|
| UI | Basic Streamlit widgets | Custom glassmorphism design |
| Animations | None | Framer Motion transitions |
| Cursor | Default | Custom glowing aurora cursor |
| Background | White | Cosmos/nebula with orbs |
| Brand upload | Bug: not passed to generate | Fixed: injected into context |
| Step transitions | Page reload | Smooth animated transitions |
| State | st.session_state | Zustand store |
| Performance | Server-rendered | Client-side SPA |
