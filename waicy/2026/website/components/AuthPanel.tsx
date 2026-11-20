'use client'
import { useLanguage } from '@/lib/i18n'

import { useState } from 'react'
import { API_BASE_URL } from '../lib/apiBase'

const TOKEN_KEY = 'printguard_access_token'
const USER_KEY = 'printguard_username'

export function loadStoredAuth(): { token: string | null; username: string | null } {
  if (typeof window === 'undefined') {
    return { token: null, username: null }
  }
  return {
    token: localStorage.getItem(TOKEN_KEY),
    username: localStorage.getItem(USER_KEY),
  }
}

export function clearStoredAuth() {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
}

export function authHeaders(token: string | null): HeadersInit {
  if (!token) return {}
  return { Authorization: `Bearer ${token}` }
}

type Mode = 'login' | 'register'

interface AuthPanelProps {
  token: string | null
  username: string | null
  onAuth: (token: string, username: string) => void
  onLogout: () => void
}

export function AuthPanel({ token, username, onAuth, onLogout }: AuthPanelProps) {
  const { t } = useLanguage()
  const [mode, setMode] = useState<Mode>('login')
  const [name, setName] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  if (token && username) {
    return (
      <div className="flex items-center justify-between gap-4 rounded-xl border-2 border-blue-100 bg-white px-4 py-3 shadow-sm">
        <p className="text-sm text-gray-700">{t("Signed in as")}{' '}<span className="font-semibold text-gray-900">{username}</span>
        </p>
        <button
          type="button"
          onClick={onLogout}
          className="text-sm font-medium text-blue-600 hover:text-blue-800"
        >{t("Log out")}{' '}</button>
      </div>
    )
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setBusy(true)
    try {
      if (mode === 'register') {
        const reg = await fetch(`${API_BASE_URL}/auth/register`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ username: name, password }),
        })
        if (!reg.ok) {
          const body = await reg.json().catch(() => ({}))
          throw new Error(body.detail || t("Registration failed"))
        }
      }

      const login = await fetch(`${API_BASE_URL}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username: name, password }),
      })
      if (!login.ok) {
        const body = await login.json().catch(() => ({}))
        throw new Error(body.detail || t("Login failed"))
      }
      const data = await login.json()
      localStorage.setItem(TOKEN_KEY, data.access_token)
      localStorage.setItem(USER_KEY, data.username)
      onAuth(data.access_token, data.username)
      setPassword('')
    } catch (err: any) {
      setError(typeof err?.message === 'string' ? err.message : t("Authentication failed"))
    } finally {
      setBusy(false)
    }
  }

  const inputClass =
    'w-full px-3 py-2 border-2 border-gray-300 rounded-lg focus:outline-none focus:border-blue-500 transition text-sm'

  return (
    <div className="rounded-2xl border-2 border-blue-100 bg-white p-6 shadow-lg">
      <div className="mb-4 flex gap-2">
        <button
          type="button"
          onClick={() => {
            setMode('login')
            setError(null)
          }}
          className={`rounded-lg px-3 py-1.5 text-sm font-semibold ${
            mode === 'login' ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-600'
          }`}
        >{t("Log in")}{' '}</button>
        <button
          type="button"
          onClick={() => {
            setMode('register')
            setError(null)
          }}
          className={`rounded-lg px-3 py-1.5 text-sm font-semibold ${
            mode === 'register' ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-600'
          }`}
        >{t("Register")}{' '}</button>
      </div>
      <p className="mb-4 text-sm text-gray-500">{t("Use a unique username (letters, numbers, underscore) and a password of at least 8 characters.")}{' '}</p>
      <form onSubmit={submit} className="space-y-3">
        <div>
          <label htmlFor="auth-username" className="mb-1 block text-sm font-medium text-gray-700">{t("Username")}{' '}</label>
          <input
            id="auth-username"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className={inputClass}
            autoComplete="username"
            required
          />
        </div>
        <div>
          <label htmlFor="auth-password" className="mb-1 block text-sm font-medium text-gray-700">{t("Password")}{' '}</label>
          <input
            id="auth-password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className={inputClass}
            autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
            required
            minLength={8}
          />
        </div>
        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {t(error)}
          </div>
        )}
        <button
          type="submit"
          disabled={busy}
          className="w-full rounded-lg bg-gradient-to-r from-blue-600 to-cyan-600 py-2.5 text-sm font-semibold text-white disabled:opacity-50"
        >
          {busy ? t("Please wait…") : mode === 'login' ? t("Log in") : t("Create account")}
        </button>
      </form>
    </div>
  )
}
