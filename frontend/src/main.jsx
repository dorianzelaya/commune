import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import App from './App.jsx'
import './styles/index.css'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App />
  </StrictMode>,
)

if ('serviceWorker' in navigator) {
  navigator.serviceWorker.register('/sw.js')
    .catch(err => console.log('Service worker registration failed:', err))
}

if (screen.orientation && screen.orientation.lock) {
  screen.orientation.lock('portrait').catch(() => {})
}
