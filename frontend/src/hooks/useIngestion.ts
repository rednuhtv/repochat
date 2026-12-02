import { useCallback, useState } from 'react'
import { ApiError, startIngestion } from '../lib/api'
import { parseSSEStream } from '../lib/sse'
import type { IngestionCompleteEvent, IngestionPhase, IngestionProgressEvent } from '../lib/types'

interface IngestionState {
  status: 'idle' | 'running' | 'done' | 'error'
  phase: IngestionPhase | null
  filesProcessed: number
  totalFiles: number
  message: string
  error: string | null
  result: IngestionCompleteEvent | null
}

const initialState: IngestionState = {
  status: 'idle',
  phase: null,
  filesProcessed: 0,
  totalFiles: 0,
  message: '',
  error: null,
  result: null,
}

export function useIngestion() {
  const [state, setState] = useState<IngestionState>(initialState)

  const ingest = useCallback(async (url: string) => {
    setState({ ...initialState, status: 'running' })
    try {
      const response = await startIngestion(url)
      for await (const evt of parseSSEStream(response)) {
        if (evt.event === 'progress') {
          const data = evt.data as IngestionProgressEvent
          setState((prev) => ({
            ...prev,
            phase: data.phase,
            filesProcessed: data.files_processed,
            totalFiles: data.total_files,
            message: data.message,
          }))
        } else if (evt.event === 'complete') {
          const data = evt.data as IngestionCompleteEvent
          setState((prev) => ({ ...prev, status: 'done', result: data }))
        } else if (evt.event === 'error') {
          const data = evt.data as { message: string }
          setState((prev) => ({ ...prev, status: 'error', error: data.message }))
        }
      }
    } catch (err) {
      const message = err instanceof ApiError ? err.message : 'Could not reach the server. Is it running?'
      setState((prev) => ({ ...prev, status: 'error', error: message }))
    }
  }, [])

  const reset = useCallback(() => setState(initialState), [])

  return { ...state, ingest, reset }
}
