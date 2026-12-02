import type { IngestionPhase } from '../lib/types'

interface Props {
  phase: IngestionPhase | null
  filesProcessed: number
  totalFiles: number
  message: string
  error: string | null
}

const PHASE_LABELS: Record<IngestionPhase, string> = {
  resolving: 'Resolving repository',
  cloning: 'Cloning repository',
  chunking: 'Parsing source files',
  embedding: 'Embedding code chunks',
  indexing: 'Indexing into vector store',
  summarizing: 'Generating repo overview',
  cached: 'Already indexed — loading cached data',
  done: 'Ready',
}

export function IngestionProgress({ phase, filesProcessed, totalFiles, message, error }: Props) {
  if (error) {
    return (
      <div className="w-full max-w-xl rounded-lg border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-300">
        {error}
      </div>
    )
  }

  if (!phase) return null

  const progressPct = totalFiles > 0 ? Math.round((filesProcessed / totalFiles) * 100) : null

  return (
    <div className="w-full max-w-xl space-y-2">
      <div className="flex items-center justify-between text-sm text-gray-300">
        <span className="flex items-center gap-2">
          <span className="h-2 w-2 animate-pulse rounded-full bg-[var(--color-accent)]" />
          {PHASE_LABELS[phase]}
        </span>
        {progressPct !== null && (
          <span className="text-gray-500">
            {filesProcessed}/{totalFiles}
          </span>
        )}
      </div>
      <div className="h-1.5 w-full overflow-hidden rounded-full bg-[var(--color-surface)]">
        <div
          className="h-full rounded-full bg-[var(--color-accent)] transition-all duration-300"
          style={{ width: progressPct !== null ? `${progressPct}%` : '30%' }}
        />
      </div>
      {message && <p className="truncate text-xs text-gray-500">{message}</p>}
    </div>
  )
}
