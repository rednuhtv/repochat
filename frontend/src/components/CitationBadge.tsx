import type { Citation } from '../lib/types'

interface Props {
  index: number
  citation: Citation
  isActive: boolean
  onClick: () => void
}

export function CitationBadge({ index, citation, isActive, onClick }: Props) {
  const fileName = citation.file_path.split('/').pop()
  return (
    <button
      onClick={onClick}
      className={`rounded-md border px-2 py-1 text-left font-mono text-xs transition ${
        isActive
          ? 'border-[var(--color-accent)] bg-[var(--color-accent)]/15 text-white'
          : 'border-[var(--color-border)] text-gray-400 hover:border-[var(--color-accent)] hover:text-white'
      }`}
      title={citation.file_path}
    >
      [{index}] {fileName}:{citation.start_line}-{citation.end_line}
    </button>
  )
}

export function citationKey(citation: Citation): string {
  return `${citation.file_path}:${citation.start_line}-${citation.end_line}`
}
