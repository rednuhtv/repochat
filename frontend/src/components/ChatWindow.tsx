import { useEffect, useRef, useState, type FormEvent } from 'react'
import type { ChatMessage, Citation } from '../lib/types'
import { MessageBubble } from './MessageBubble'
import { SuggestedQuestions } from './SuggestedQuestions'

interface Props {
  messages: ChatMessage[]
  statusPhase: 'retrieving' | 'generating' | null
  onSend: (text: string) => void
  activeCitationKey: string | null
  onSelectCitation: (citation: Citation) => void
  suggestedQuestions: string[]
}

const STATUS_LABELS: Record<'retrieving' | 'generating', string> = {
  retrieving: 'Searching the codebase…',
  generating: 'Writing an answer…',
}

export function ChatWindow({
  messages,
  statusPhase,
  onSend,
  activeCitationKey,
  onSelectCitation,
  suggestedQuestions,
}: Props) {
  const [input, setInput] = useState('')
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  function handleSubmit(e: FormEvent) {
    e.preventDefault()
    if (!input.trim()) return
    onSend(input)
    setInput('')
  }

  return (
    <div className="flex h-full flex-col">
      <div className="flex-1 space-y-4 overflow-y-auto px-4 py-4">
        {messages.length === 0 && (
          <>
            <p className="pt-8 text-center text-sm text-gray-500">Ask a question about this repository to get started.</p>
            <SuggestedQuestions questions={suggestedQuestions} onSelect={onSend} />
          </>
        )}
        {messages.map((message) => (
          <MessageBubble
            key={message.id}
            message={message}
            activeCitationKey={activeCitationKey}
            onSelectCitation={onSelectCitation}
          />
        ))}
        {statusPhase && (
          <p className="flex items-center gap-2 text-xs text-gray-500">
            <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-[var(--color-accent)]" />
            {STATUS_LABELS[statusPhase]}
          </p>
        )}
        <div ref={bottomRef} />
      </div>
      <form onSubmit={handleSubmit} className="flex gap-2 border-t border-[var(--color-border)] p-3">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about this codebase…"
          className="flex-1 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] px-3 py-2 text-sm text-white placeholder:text-gray-500 focus:border-[var(--color-accent)] focus:outline-none"
        />
        <button
          type="submit"
          className="rounded-lg bg-[var(--color-accent)] px-4 py-2 text-sm font-medium text-white transition hover:bg-indigo-500"
        >
          Send
        </button>
      </form>
    </div>
  )
}
