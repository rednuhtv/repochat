import type { ApiErrorBody } from './types'

export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'

export class ApiError extends Error {
  errorCode: string
  constructor(body: ApiErrorBody) {
    super(body.message)
    this.errorCode = body.error_code
  }
}

async function assertOkOrThrow(response: Response): Promise<void> {
  if (response.ok) return
  const body = (await response.json().catch(() => null)) as ApiErrorBody | null
  throw new ApiError(body ?? { error_code: 'unknown_error', message: `Request failed (${response.status})` })
}

export async function startIngestion(url: string): Promise<Response> {
  const response = await fetch(`${API_BASE_URL}/api/repos`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url }),
  })
  await assertOkOrThrow(response)
  return response
}

export async function sendChatMessage(
  repoId: string,
  message: string,
  sessionId: string | null
): Promise<Response> {
  const response = await fetch(`${API_BASE_URL}/api/chat/${repoId}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, session_id: sessionId }),
  })
  await assertOkOrThrow(response)
  return response
}
