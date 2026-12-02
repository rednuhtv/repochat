import { useCallback, useRef, useState } from 'react'
import { ApiError, sendChatMessage } from '../lib/api'
import { parseSSEStream } from '../lib/sse'
import type { ChatMessage, Citation } from '../lib/types'

function newId(): string {
  return crypto.randomUUID()
}

export function useChatStream(repoId: string) {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [statusPhase, setStatusPhase] = useState<'retrieving' | 'generating' | null>(null)
  const sessionIdRef = useRef<string>(newId())

  const updateAssistantMessage = useCallback((id: string, patch: Partial<ChatMessage>) => {
    setMessages((prev) => prev.map((m) => (m.id === id ? { ...m, ...patch } : m)))
  }, [])

  const sendMessage = useCallback(
    async (text: string) => {
      const trimmed = text.trim()
      if (!trimmed) return

      const userMessage: ChatMessage = {
        id: newId(),
        role: 'user',
        content: trimmed,
        citations: [],
        isStreaming: false,
        error: null,
      }
      const assistantId = newId()
      const assistantMessage: ChatMessage = {
        id: assistantId,
        role: 'assistant',
        content: '',
        citations: [],
        isStreaming: true,
        error: null,
      }
      setMessages((prev) => [...prev, userMessage, assistantMessage])
      setStatusPhase('retrieving')

      try {
        const response = await sendChatMessage(repoId, trimmed, sessionIdRef.current)
        for await (const evt of parseSSEStream(response)) {
          if (evt.event === 'status') {
            setStatusPhase((evt.data as { phase: 'retrieving' | 'generating' }).phase)
          } else if (evt.event === 'token') {
            const { text: token } = evt.data as { text: string }
            setMessages((prev) =>
              prev.map((m) => (m.id === assistantId ? { ...m, content: m.content + token } : m))
            )
          } else if (evt.event === 'citations') {
            const { citations } = evt.data as { citations: Citation[] }
            updateAssistantMessage(assistantId, { citations })
          } else if (evt.event === 'error') {
            const { message } = evt.data as { message: string }
            updateAssistantMessage(assistantId, { error: message, isStreaming: false })
          } else if (evt.event === 'done') {
            updateAssistantMessage(assistantId, { isStreaming: false })
          }
        }
      } catch (err) {
        const message = err instanceof ApiError ? err.message : 'Could not reach the server. Is it running?'
        updateAssistantMessage(assistantId, { error: message, isStreaming: false })
      } finally {
        setStatusPhase(null)
      }
    },
    [repoId, updateAssistantMessage]
  )

  return { messages, sendMessage, statusPhase, sessionId: sessionIdRef.current }
}
