import { useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent, type ReactNode } from 'react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Skeleton } from '@/components/ui/skeleton'
import { applySession, authRequest, register, useSession } from '@/lib/session'

function LoginForm() {
  const client = useQueryClient()
  const [creating, setCreating] = useState(false)
  const [name, setName] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState(new URLSearchParams(location.search).has('verified')
    ? 'Adresse confirmée. Vous pouvez vous connecter.' : '')
  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setError('')
    setNotice('')
    try {
      if (creating) {
        setNotice((await register(name.trim(), password)).message)
        setCreating(false)
        setPassword('')
      } else {
        applySession(client, await authRequest('login', { name: name.trim(), password }))
      }
    } catch (err) {
      setError((err as Error).message)
    }
  }
  return (
    <div className="flex min-h-screen items-center justify-center bg-background p-4 text-foreground">
      <Card className="w-full max-w-sm">
        <CardHeader><CardTitle>{creating ? 'Créer un compte' : 'Connexion à VeriClaim'}</CardTitle></CardHeader>
        <CardContent>
          <form onSubmit={submit} className="space-y-3">
            <Input aria-label="E-mail ou nom" placeholder={creating ? 'Adresse e-mail' : 'E-mail ou nom'} type={creating ? 'email' : 'text'} autoComplete="username" value={name} onChange={(e) => setName(e.target.value)} />
            <Input aria-label="Mot de passe" placeholder={creating ? 'Mot de passe (8 caractères minimum)' : 'Mot de passe'} type="password" autoComplete={creating ? 'new-password' : 'current-password'} value={password} onChange={(e) => setPassword(e.target.value)} />
            {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
            {notice && <p role="status" className="text-sm text-muted-foreground">{notice}</p>}
            <Button type="submit" className="w-full" disabled={!name.trim() || !password}>{creating ? 'Créer le compte' : 'Se connecter'}</Button>
            <button type="button" className="w-full text-sm text-primary underline" onClick={() => { setCreating(!creating); setError(''); setNotice('') }}>
              {creating ? 'J’ai déjà un compte' : 'Créer un compte'}
            </button>
          </form>
        </CardContent>
      </Card>
    </div>
  )
}

export function AuthGate({ children }: { children: ReactNode }) {
  const session = useSession()
  if (session.isPending) return <Skeleton className="m-4 h-96" />
  // if the check itself fails, show the app: its own requests report the API problem
  if (session.data?.login_required && !session.data.user) return <LoginForm />
  return children
}
