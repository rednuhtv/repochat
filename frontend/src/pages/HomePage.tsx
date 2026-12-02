import { useEffect } from 'react'
import { useIngestion } from '../hooks/useIngestion'
import { RepoUrlForm } from '../components/RepoUrlForm'
import { IngestionProgress } from '../components/IngestionProgress'
import type { RepoDetail } from '../lib/types'

interface Props {
  onReady: (repo: RepoDetail) => void
}

export function HomePage({ onReady }: Props) {
  const { status, phase, filesProcessed, totalFiles, message, error, result, ingest, reset } = useIngestion()

  useEffect(() => {
    if (status === 'done' && result) onReady(result)
  }, [status, result, onReady])

  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-8 px-4">
      <div className="text-center">
        <h1 className="text-3xl font-semibold text-white">RepoChat</h1>
        <p className="mt-2 text-sm text-gray-400">
          Paste a public GitHub repo URL and chat with the codebase — with exact file and line citations.
        </p>
      </div>

      <RepoUrlForm
        onSubmit={(url) => {
          reset()
          ingest(url)
        }}
        disabled={status === 'running'}
      />

      <IngestionProgress
        phase={phase}
        filesProcessed={filesProcessed}
        totalFiles={totalFiles}
        message={message}
        error={error}
      />
    </div>
  )
}
