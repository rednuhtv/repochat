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
  | 'summarizing'
  | 'cached'
  | 'done'

export interface IngestionProgressEvent {
  phase: IngestionPhase
  files_processed: number
  total_files: number
  message: string
}

export interface RepoOverview {
  summary: string
  languages: string[]
  key_folders: string[]
  entry_points: string[]
  mermaid_diagram: string
  suggested_questions: string[]
}

export interface RepoDetail {
  repo_id: string
  collection_name: string
  commit_sha: string
  total_files: number
  total_chunks: number
  overview: RepoOverview | null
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
