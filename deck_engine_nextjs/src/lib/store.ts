import { create } from 'zustand'

export type Step = 'entry' | 'configure' | 'clarify' | 'preview' | 'export'
export type DeckType = 'Executive Review' | 'Strategy Presentation' | 'Investor Deck' | 'Sales Pitch' | 'Research Insights' | 'Custom Deck'

interface BrainSession {
  id: string
  messages: { role: string; content: string }[]
  turn: number
  synthesized: boolean
  cognitiveBrief: any | null
}

interface DeckStore {
  step: Step
  deckType: DeckType
  userPrompt: string
  theme: string
  tone: string
  visualDensity: string
  audience: string
  sessionId: string | null
  brandProfileId: string | null
  brandSchemaId: string | null
  brandData: any | null
  deckJson: any | null
  pptxPath: string | null
  clarificationAnswers: Record<string, string>
  selectedSlide: number
  enableImages: boolean
  enableAiImages: boolean
  userId: string
  brainMode: boolean
  brainSession: BrainSession | null
  cognitiveBrief: any | null
  uploadedAssets: any[]

  setStep: (s: Step) => void
  setDeckType: (t: DeckType) => void
  setUserPrompt: (p: string) => void
  setTheme: (t: string) => void
  setTone: (t: string) => void
  setVisualDensity: (d: string) => void
  setAudience: (a: string) => void
  setSessionId: (id: string | null) => void
  setBrandProfileId: (id: string | null) => void
  setBrandSchemaId: (id: string | null) => void
  setBrandData: (d: any) => void
  setDeckJson: (d: any) => void
  setPptxPath: (p: string | null) => void
  setClarificationAnswers: (a: Record<string, string>) => void
  setSelectedSlide: (i: number) => void
  setEnableImages: (v: boolean) => void
  setEnableAiImages: (v: boolean) => void
  setBrainMode: (v: boolean) => void
  setBrainSession: (s: BrainSession | null) => void
  setCognitiveBrief: (b: any) => void
  addUploadedAssets: (a: any) => void
  updateSlide: (i: number, data: Partial<any>) => void
  deleteSlide: (i: number) => void
  reset: () => void
}

const INIT: Omit<DeckStore, keyof Omit<DeckStore, keyof Object>> = {
  step: 'entry',
  deckType: 'Executive Review',
  userPrompt: '',
  theme: 'Executive Dark',
  tone: 'Professional',
  visualDensity: 'Medium',
  audience: 'Business Executives',
  sessionId: null,
  brandProfileId: null,
  brandSchemaId: null,
  brandData: null,
  deckJson: null,
  pptxPath: null,
  clarificationAnswers: {},
  selectedSlide: 0,
  enableImages: false,
  enableAiImages: false,
  userId: 'default',
  brainMode: false,
  brainSession: null,
  cognitiveBrief: null,
  uploadedAssets: [],
}

export const useDeckStore = create<DeckStore>((set, get) => ({
  ...INIT,
  setStep:                (s)  => set({ step: s }),
  setDeckType:            (t)  => set({ deckType: t }),
  setUserPrompt:          (p)  => set({ userPrompt: p }),
  setTheme:               (t)  => set({ theme: t }),
  setTone:                (t)  => set({ tone: t }),
  setVisualDensity:       (d)  => set({ visualDensity: d }),
  setAudience:            (a)  => set({ audience: a }),
  setSessionId:           (id) => set({ sessionId: id }),
  setBrandProfileId:      (id) => set({ brandProfileId: id }),
  setBrandSchemaId:       (id) => set({ brandSchemaId: id }),
  setBrandData:           (d)  => set({ brandData: d }),
  setDeckJson:            (d)  => set({ deckJson: d }),
  setPptxPath:            (p)  => set({ pptxPath: p }),
  setClarificationAnswers:(a)  => set({ clarificationAnswers: a }),
  setSelectedSlide:       (i)  => set({ selectedSlide: i }),
  setEnableImages:        (v)  => set({ enableImages: v }),
  setEnableAiImages:      (v)  => set({ enableAiImages: v }),
  setBrainMode:           (v)  => set({ brainMode: v }),
  setBrainSession:        (s)  => set({ brainSession: s }),
  setCognitiveBrief:      (b)  => set({ cognitiveBrief: b }),
  addUploadedAssets:      (a)  => set(s => ({ uploadedAssets: [...s.uploadedAssets, a] })),

  updateSlide: (i, data) => set(s => {
    if (!s.deckJson?.slides) return {}
    const slides = [...s.deckJson.slides]
    slides[i] = { ...slides[i], ...data }
    return { deckJson: { ...s.deckJson, slides } }
  }),
  deleteSlide: (i) => set(s => {
    if (!s.deckJson?.slides) return {}
    const slides = s.deckJson.slides.filter((_: any, idx: number) => idx !== i)
    const sel    = Math.min(s.selectedSlide, Math.max(0, slides.length - 1))
    return { deckJson: { ...s.deckJson, slides }, selectedSlide: sel }
  }),
  reset: () => set({ ...INIT }),
}))
