import { useState } from 'react'
import { HomePage } from './pages/HomePage'
import { ChatPage } from './pages/ChatPage'

function App() {
  const [repoId, setRepoId] = useState<string | null>(null)

  if (repoId) {
    return <ChatPage repoId={repoId} onBack={() => setRepoId(null)} />
  }
  return <HomePage onReady={setRepoId} />
}

export default App
