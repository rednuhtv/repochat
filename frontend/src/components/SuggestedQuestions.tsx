interface Props {
  questions: string[]
  onSelect: (question: string) => void
}

export function SuggestedQuestions({ questions, onSelect }: Props) {
  if (questions.length === 0) return null

  return (
    <div className="mx-auto max-w-md space-y-2 pt-4">
      <p className="text-center text-xs text-gray-500">Try asking:</p>
      <div className="flex flex-col gap-2">
        {questions.map((question) => (
          <button
            key={question}
            onClick={() => onSelect(question)}
            className="rounded-lg border border-[var(--color-border)] px-3 py-2 text-left text-sm text-gray-300 transition hover:border-[var(--color-accent)] hover:text-white"
          >
            {question}
          </button>
        ))}
      </div>
    </div>
  )
}
