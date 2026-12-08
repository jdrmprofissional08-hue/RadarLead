import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router'
import App from './App.jsx'
import ErroFatal from './components/ErroFatal.jsx'
import './index.css'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <ErroFatal>
      <BrowserRouter>
        <App />
      </BrowserRouter>
    </ErroFatal>
  </StrictMode>
)
