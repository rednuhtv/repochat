import { useState } from 'react'
import { useChatStream } from '../hooks/useChatStream'
import { ChatWindow } from '../components/ChatWindow'
import { CodeViewerPanel } from '../components/CodeViewerPanel'
import { RepoOverviewCard } from '../components/RepoOverviewCard'
import { citationKey } from '../components/CitationBadge'
import type { Citation, RepoDetail } from '../lib/types'

interface Props {
  repo: RepoDetail
  onBack: () => void
}

export function ChatPage({ repo, onBack }: Props) {
  const { messages, sendMessage, statusPhase } = useChatStream(repo.repo_id)
  const [selectedCitation, setSelectedCitation] = useState<Citation | null>(null)

  return (
    <div className="flex h-screen flex-col">
      <header className="flex items-center justify-between border-b border-[var(--color-border)] px-4 py-3">
        <button onClick={onBack} className="text-sm text-gray-400 hover:text-white">
          ← New repo
        </button>
        <span className="font-mono text-xs text-gray-500">{repo.repo_id}</span>
      </header>
      <div className="flex flex-1 overflow-hidden">
        {repo.overview && (
          <div className="w-[280px] shrink-0 border-r border-[var(--color-border)]">
            <RepoOverviewCard overview={repo.overview} />
          </div>
        )}
        <div className="flex-1 border-r border-[var(--color-border)]">
          <ChatWindow
            messages={messages}
            statusPhase={statusPhase}
            onSend={sendMessage}
            activeCitationKey={selectedCitation ? citationKey(selectedCitation) : null}
            onSelectCitation={setSelectedCitation}
            suggestedQuestions={repo.overview?.suggested_questions ?? []}
          />
        </div>
        <div className="w-[40%] min-w-[320px]">
          <CodeViewerPanel citation={selectedCitation} />
        </div>
      </div>
    </div>
  )
}
