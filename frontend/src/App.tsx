import { useState } from 'react'
import { HomePage } from './pages/HomePage'
import { ChatPage } from './pages/ChatPage'
import type { RepoDetail } from './lib/types'

function App() {
  const [repo, setRepo] = useState<RepoDetail | null>(null)

  if (repo) {
    return <ChatPage repo={repo} onBack={() => setRepo(null)} />
  }
  return <HomePage onReady={setRepo} />
}

export default App
