import { useState, type FormEvent } from 'react'

interface Props {
  onSubmit: (url: string) => void
  disabled: boolean
}

const GITHUB_URL_PATTERN = /^https:\/\/github\.com\/[\w.-]+\/[\w.-]+\/?$/

export function RepoUrlForm({ onSubmit, disabled }: Props) {
  const [url, setUrl] = useState('')
  const [touched, setTouched] = useState(false)

  const isValid = GITHUB_URL_PATTERN.test(url.trim())

  function handleSubmit(e: FormEvent) {
    e.preventDefault()
    setTouched(true)
    if (isValid) onSubmit(url.trim())
  }

  return (
    <form onSubmit={handleSubmit} className="flex w-full max-w-xl flex-col gap-2">
      <div className="flex gap-2">
        <input
          type="text"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          placeholder="https://github.com/owner/repo"
          disabled={disabled}
          className="flex-1 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] px-4 py-2.5 text-sm text-white placeholder:text-gray-500 focus:border-[var(--color-accent)] focus:outline-none disabled:opacity-50"
        />
        <button
          type="submit"
          disabled={disabled}
          className="rounded-lg bg-[var(--color-accent)] px-5 py-2.5 text-sm font-medium text-white transition hover:bg-indigo-500 disabled:opacity-50"
        >
          {disabled ? 'Ingesting…' : 'Chat with repo'}
        </button>
      </div>
      {touched && !isValid && url.length > 0 && (
        <p className="text-xs text-red-400">Enter a public GitHub repo URL, e.g. https://github.com/owner/repo</p>
      )}
    </form>
  )
}
