import { PrismLight as SyntaxHighlighter } from 'react-syntax-highlighter'
import go from 'react-syntax-highlighter/dist/esm/languages/prism/go'
import java from 'react-syntax-highlighter/dist/esm/languages/prism/java'
import javascript from 'react-syntax-highlighter/dist/esm/languages/prism/javascript'
import json from 'react-syntax-highlighter/dist/esm/languages/prism/json'
import jsx from 'react-syntax-highlighter/dist/esm/languages/prism/jsx'
import markdown from 'react-syntax-highlighter/dist/esm/languages/prism/markdown'
import python from 'react-syntax-highlighter/dist/esm/languages/prism/python'
import tsx from 'react-syntax-highlighter/dist/esm/languages/prism/tsx'
import typescript from 'react-syntax-highlighter/dist/esm/languages/prism/typescript'
import yaml from 'react-syntax-highlighter/dist/esm/languages/prism/yaml'
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism'
import type { Citation } from '../lib/types'

for (const [name, lang] of Object.entries({ python, javascript, jsx, typescript, tsx, java, go, json, yaml, markdown })) {
  SyntaxHighlighter.registerLanguage(name, lang)
}

interface Props {
  citation: Citation | null
}

export function CodeViewerPanel({ citation }: Props) {
  if (!citation) {
    return (
      <div className="flex h-full items-center justify-center px-4 text-center text-sm text-gray-500">
        Click a citation in the chat to view the source code here.
      </div>
    )
  }

  return (
    <div className="flex h-full flex-col overflow-hidden">
      <div className="border-b border-[var(--color-border)] px-4 py-3">
        <p className="truncate font-mono text-sm text-white">{citation.file_path}</p>
        <p className="text-xs text-gray-500">
          {citation.symbol_name ? `${citation.symbol_name} · ` : ''}
          lines {citation.start_line}-{citation.end_line}
        </p>
      </div>
      <div className="flex-1 overflow-auto">
        <SyntaxHighlighter
          language={guessLanguage(citation.file_path) ?? 'markdown'}
          style={vscDarkPlus}
          showLineNumbers
          startingLineNumber={citation.start_line}
          customStyle={{ margin: 0, minHeight: '100%', background: 'transparent', fontSize: '0.8rem' }}
        >
          {citation.code}
        </SyntaxHighlighter>
      </div>
    </div>
  )
}

function guessLanguage(filePath: string): string | undefined {
  const ext = filePath.split('.').pop()?.toLowerCase() ?? ''
  const map: Record<string, string> = {
    py: 'python',
    js: 'javascript',
    jsx: 'jsx',
    mjs: 'javascript',
    cjs: 'javascript',
    ts: 'typescript',
    tsx: 'tsx',
    java: 'java',
    go: 'go',
    md: 'markdown',
    json: 'json',
    yml: 'yaml',
    yaml: 'yaml',
  }
  return map[ext]
}
