import axios from 'axios'

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8000'

export const api = axios.create({ baseURL: API_BASE, timeout: 120000 })

export const apiClient = {
  // Core
  createSession:    (d: any) => api.post('/sessions', d).then(r => r.data),
  updateSession:    (id: string, d: any) => api.put(`/sessions/${id}`, d).then(r => r.data),
  getSessions:      () => api.get('/sessions').then(r => r.data),
  getClarification: (d: any) => api.post('/clarify', d).then(r => r.data),
  generateDeck:     (d: any) => api.post('/generate', d).then(r => r.data),
  buildPptx:        (d: any) => api.post('/build-pptx', d).then(r => r.data),
  regenerateSlide:  (d: any) => api.post('/slides/regenerate', d).then(r => r.data),
  getThemes:        () => api.get('/themes').then(r => r.data),

  // Brand Intelligence
  uploadPptxBrand: (file: File) => {
    const fd = new FormData(); fd.append('file', file)
    return api.post('/brand/upload-pptx', fd, { headers: { 'Content-Type': 'multipart/form-data' } }).then(r => r.data)
  },
  uploadPdfBrand: (file: File) => {
    const fd = new FormData(); fd.append('file', file)
    return api.post('/brand/upload-pdf', fd, { headers: { 'Content-Type': 'multipart/form-data' } }).then(r => r.data)
  },
  listBrandSchemas: () => api.get('/brand/schemas').then(r => r.data),

  // Cognitive Assets
  uploadAssetDoc: (file: File) => {
    const fd = new FormData(); fd.append('file', file)
    return api.post('/assets/upload', fd, { headers: { 'Content-Type': 'multipart/form-data' } }).then(r => r.data)
  },

  // Visual Intent
  getVisualSpecs: (slides: any[], deckType: string, theme: string) =>
    api.post('/visual/intent', { slides, deck_type: deckType, theme }).then(r => r.data),

  // Deck Memory
  getMemory:       (userId = 'default') => api.get(`/memory/${userId}`).then(r => r.data),
  getMemoryContext:(userId = 'default') => api.get(`/memory/${userId}/context`).then(r => r.data),
  resetMemory:     (userId = 'default') => api.delete(`/memory/${userId}`).then(r => r.data),

  // Brain Mode
  startBrain: (deckType: string, userId = 'default') =>
    api.post('/brain/start', { deck_type: deckType, user_id: userId }).then(r => r.data),
  brainChat: (brainSessionId: string, message: string, userId = 'default') =>
    api.post('/brain/chat', { brain_session_id: brainSessionId, message, user_id: userId }).then(r => r.data),

  // Data
  getKpiSummary: () => api.get('/data/kpi-summary').then(r => r.data),
  uploadDataset: (file: File) => {
    const fd = new FormData(); fd.append('file', file)
    return api.post('/data/upload', fd, { headers: { 'Content-Type': 'multipart/form-data' } }).then(r => r.data)
  },

  // Download
  downloadPptx: async (filePath: string): Promise<void> => {
    const filename = filePath.replace(/\\/g, '/').split('/').filter(Boolean).pop() || 'presentation.pptx'
    const a = document.createElement('a')
    a.href = `${API_BASE}/download/${filename}`
    a.download = filename
    a.target = '_blank'
    document.body.appendChild(a); a.click(); document.body.removeChild(a)
  },
}
