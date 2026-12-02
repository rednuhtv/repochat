import type { RepoOverview } from '../lib/types'
import { MermaidDiagram } from './MermaidDiagram'

interface Props {
  overview: RepoOverview
}

export function RepoOverviewCard({ overview }: Props) {
  return (
    <div className="space-y-4 overflow-y-auto p-4 text-sm">
      {overview.summary && <p className="text-gray-300">{overview.summary}</p>}

      {overview.languages.length > 0 && (
        <div>
          <p className="mb-1.5 text-xs font-medium uppercase tracking-wide text-gray-500">Languages</p>
          <div className="flex flex-wrap gap-1.5">
            {overview.languages.map((lang) => (
              <span key={lang} className="rounded-full bg-[var(--color-surface)] px-2 py-0.5 text-xs text-gray-300">
                {lang}
              </span>
            ))}
          </div>
        </div>
      )}

      {overview.key_folders.length > 0 && (
        <div>
          <p className="mb-1.5 text-xs font-medium uppercase tracking-wide text-gray-500">Key folders</p>
          <ul className="space-y-0.5 font-mono text-xs text-gray-400">
            {overview.key_folders.map((folder) => (
              <li key={folder}>{folder}/</li>
            ))}
          </ul>
        </div>
      )}

      {overview.entry_points.length > 0 && (
        <div>
          <p className="mb-1.5 text-xs font-medium uppercase tracking-wide text-gray-500">Entry points</p>
          <ul className="space-y-0.5 font-mono text-xs text-gray-400">
            {overview.entry_points.map((entry) => (
              <li key={entry}>{entry}</li>
            ))}
          </ul>
        </div>
      )}

      {overview.mermaid_diagram && (
        <div>
          <p className="mb-1.5 text-xs font-medium uppercase tracking-wide text-gray-500">Architecture</p>
          <MermaidDiagram diagram={overview.mermaid_diagram} />
        </div>
      )}
    </div>
  )
}
