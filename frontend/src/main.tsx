import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import App from './app/App'
import { AppProviders } from './app/providers'
import '@/shared/styles/tokens.css'
import '@/shared/styles/base.css'

const container = document.getElementById('root')
if (!container) throw new Error('Root element #root introuvable')

createRoot(container).render(
  <StrictMode>
    <AppProviders>
      <App />
    </AppProviders>
  </StrictMode>,
)
