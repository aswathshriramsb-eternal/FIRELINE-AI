import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'
import { VirtualPhoneProvider } from './context/VirtualPhoneContext'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <VirtualPhoneProvider>
      <App />
    </VirtualPhoneProvider>
  </StrictMode>,
)
