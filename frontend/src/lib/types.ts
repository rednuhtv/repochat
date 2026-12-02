export interface Citation {
  file_path: string
  start_line: number
  end_line: number
  symbol_name: string | null
  code: string
}

export type IngestionPhase =
  | 'resolving'
  | 'cloning'
  | 'chunking'
  | 'embedding'
  | 'indexing'
  | 'cached'
  | 'done'

export interface IngestionProgressEvent {
  phase: IngestionPhase
  files_processed: number
  total_files: number
  message: string
}

export interface IngestionCompleteEvent {
  repo_id: string
  collection_name: string
  commit_sha: string
  total_files: number
  total_chunks: number
}

export interface ChatStatusEvent {
  phase: 'retrieving' | 'generating'
}

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  citations: Citation[]
  isStreaming: boolean
  error: string | null
}

export interface ApiErrorBody {
  error_code: string
  message: string
}
