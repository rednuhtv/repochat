import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import type { ChatMessage, Citation } from '../lib/types'
import { CitationBadge, citationKey } from './CitationBadge'

interface Props {
  message: ChatMessage
  activeCitationKey: string | null
  onSelectCitation: (citation: Citation) => void
}

// The model is instructed to cite sources inline as "[1]", "[2]", etc. matching
// the order of the citations list. We turn those into clickable markdown links
// so the user can jump straight from the prose to the referenced code.
function linkifyCitations(content: string): string {
  return content.replace(/\[(\d+)\]/g, (match, n) => `[${match}](#cite-${n})`)
}

export function MessageBubble({ message, activeCitationKey, onSelectCitation }: Props) {
  const isUser = message.role === 'user'

  function handleInlineCiteClick(n: number) {
    const citation = message.citations[n - 1]
    if (citation) onSelectCitation(citation)
  }

  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}>
      <div
        className={`max-w-[85%] rounded-xl px-4 py-3 text-sm ${
          isUser ? 'bg-[var(--color-accent)] text-white' : 'bg-[var(--color-surface)] text-gray-100'
        }`}
      >
        {isUser ? (
          <p className="whitespace-pre-wrap">{message.content}</p>
        ) : (
          <div className="prose-chat">
            <ReactMarkdown
              remarkPlugins={[remarkGfm]}
              components={{
                a: ({ href, children }) => {
                  const match = href?.match(/^#cite-(\d+)$/)
                  if (!match) return <a href={href}>{children}</a>
                  return (
                    <button
                      onClick={() => handleInlineCiteClick(Number(match[1]))}
                      className="rounded bg-[var(--color-accent)]/20 px-1 font-mono text-xs text-[var(--color-accent)] hover:bg-[var(--color-accent)]/30"
                    >
                      {children}
                    </button>
                  )
                },
              }}
            >
              {linkifyCitations(message.content) || (message.isStreaming ? '…' : '')}
            </ReactMarkdown>
          </div>
        )}

        {message.error && <p className="mt-2 text-xs text-red-400">{message.error}</p>}

        {message.citations.length > 0 && (
          <div className="mt-3 flex flex-wrap gap-1.5 border-t border-white/10 pt-2">
            {message.citations.map((citation, i) => (
              <CitationBadge
                key={citationKey(citation)}
                index={i + 1}
                citation={citation}
                isActive={activeCitationKey === citationKey(citation)}
                onClick={() => onSelectCitation(citation)}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
