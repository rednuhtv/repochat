import mermaid from 'mermaid'
import { useEffect, useId, useRef, useState } from 'react'

mermaid.initialize({ startOnLoad: false, theme: 'dark' })

interface Props {
  diagram: string
}

export function MermaidDiagram({ diagram }: Props) {
  const containerRef = useRef<HTMLDivElement>(null)
  const renderId = useId().replace(/:/g, '')
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    setError(null)

    mermaid
      .render(`mermaid-${renderId}`, diagram)
      .then(({ svg }) => {
        if (!cancelled && containerRef.current) containerRef.current.innerHTML = svg
      })
      .catch(() => {
        if (!cancelled) setError('Could not render the architecture diagram.')
      })

    return () => {
      cancelled = true
    }
  }, [diagram, renderId])

  if (error) return <p className="text-xs text-gray-500">{error}</p>
  return <div ref={containerRef} className="overflow-x-auto" />
}
