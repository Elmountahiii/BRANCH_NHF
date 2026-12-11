import { useQuery, useQueryClient, type QueryClient } from '@tanstack/react-query'
import { useEffect } from 'react'
import { USE_MOCKS } from '@/api'

export interface User { name: string; role: 'client' | 'agent' | 'reviewer' }
export interface Session { login_required: boolean; user: User | null }

const BASE_URL = (import.meta.env.VITE_API_URL ?? 'http://localhost:8000').replace(/\/$/, '')
const OPEN: Session = { login_required: false, user: null }

async function call<T>(path: string, body?: object, method = 'POST'): Promise<T> {
  const res = await fetch(`${BASE_URL}/api/auth/${path}`, {
    method, credentials: 'include',
    headers: body && { 'Content-Type': 'application/json' }, body: body && JSON.stringify(body),
  })
  if (!res.ok) throw new Error(ERRORS[res.status] ?? `Erreur ${res.status}`)
  return res.json()
}

const ERRORS: Record<number, string> = {
  401: 'Nom ou mot de passe incorrect',
  403: 'Confirmez d’abord votre adresse e-mail (voir le message reçu)',
  422: 'Adresse e-mail invalide ou mot de passe trop court (8 caractères minimum)',
  503: 'Inscription indisponible : l’envoi d’e-mails n’est pas configuré',
}

/** The session cookie is HttpOnly: the browser sends it, this code never reads it. */
export const authRequest = (path: 'me' | 'login' | 'logout', body?: object) =>
  call<Session>(path, body, path === 'me' ? 'GET' : 'POST')

export const register = (email: string, password: string) =>
  call<{ message: string }>('register', { email, password })

/** Switch user: drop everything cached for the previous one, but keep the session query the app is watching. */
export function applySession(client: QueryClient, session: Session) {
  client.removeQueries({ predicate: (q) => q.queryKey[0] !== 'session' })
  client.setQueryData(['session'], session)
}

export function useSession() {
  const client = useQueryClient()
  const session = useQuery({ queryKey: ['session'], queryFn: () => (USE_MOCKS ? OPEN : authRequest('me')) })
  // the API client raises this when a request comes back 401 (session expired)
  useEffect(() => {
    const expired = () => client.invalidateQueries({ queryKey: ['session'] })
    window.addEventListener('vericlaim:unauthorized', expired)
    return () => window.removeEventListener('vericlaim:unauthorized', expired)
  }, [client])
  return session
}
