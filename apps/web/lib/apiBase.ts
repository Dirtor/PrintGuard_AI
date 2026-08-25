/**
 * Browser API base URL.
 * Empty string = same origin (recommended behind nginx).
 * Local `next dev` defaults to the API on :8000 when unset.
 */
export const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_BASE_URL ??
  (process.env.NODE_ENV === 'production' ? '' : 'http://localhost:8000')
).replace(/\/$/, '')
