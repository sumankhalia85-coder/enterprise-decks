import type { Metadata } from 'next'
import './globals.css'
import { Toaster } from 'react-hot-toast'

export const metadata: Metadata = {
  title: 'Deck Engine — AI Presentation Platform',
  description: 'AI-Powered Organizational Narrative & Brand-Consistent Presentation Platform',
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        {children}
        <Toaster
          position="bottom-right"
          toastOptions={{
            style: {
              background: 'rgba(6, 13, 26, 0.95)',
              border: '1px solid rgba(0, 212, 255, 0.25)',
              color: '#cadcfc',
              fontFamily: 'var(--font-body)',
              backdropFilter: 'blur(20px)',
            },
            success: {
              iconTheme: { primary: '#00d4ff', secondary: '#020408' },
            },
            error: {
              iconTheme: { primary: '#ff6b6b', secondary: '#020408' },
            },
          }}
        />
      </body>
    </html>
  )
}
