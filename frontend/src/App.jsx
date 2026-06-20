import { Routes, Route } from 'react-router-dom'
import LandingPage from './pages/LandingPage.jsx'
import AppPage from './pages/AppPage.jsx'
import ChatPage from './pages/ChatPage.jsx'

function App() {
  return (
    <Routes>
      <Route path="/"             element={<LandingPage />} />
      <Route path="/app"          element={<AppPage />} />
      <Route path="/chat/:repoId" element={<ChatPage />} />
    </Routes>
  )
}

export default App
