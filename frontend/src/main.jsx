import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import App from './App.jsx'
import './styles/index.css'
import { installStandaloneViewportGuard } from './utils/standaloneViewport'
import { installThemeChrome } from './utils/themeChrome'

installStandaloneViewportGuard()
installThemeChrome()

async function loadLaunchFonts() {
  if (!document.fonts) return false

  let timeout
  const ready = Promise.all([
    document.fonts.load('400 16px Inter'),
    document.fonts.load('500 22px Lora'),
    document.fonts.load('italic 400 16px Lora'),
  ]).then(faces => faces.every(group => group.length > 0), () => false)

  // Keep the launch view until the fonts are ready. If a download stalls,
  // keep the fallback for this opening so a late font cannot reflow Home.
  const deadline = new Promise(resolve => { timeout = setTimeout(() => resolve(false), 1200) })
  return Promise.race([ready, deadline]).finally(() => clearTimeout(timeout))
}

loadLaunchFonts().then(ready => {
  if (!ready) document.documentElement.setAttribute('data-font-fallback', '')
  createRoot(document.getElementById('root')).render(
    <StrictMode>
      <App />
    </StrictMode>,
  )
})

if ('serviceWorker' in navigator) {
  navigator.serviceWorker.register('/sw.js')
    .catch(err => console.log('Service worker registration failed:', err))
}

if (screen.orientation && screen.orientation.lock) {
  screen.orientation.lock('portrait').catch(() => {})
}
