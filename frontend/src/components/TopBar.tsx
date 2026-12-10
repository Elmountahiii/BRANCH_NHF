import { useQueryClient } from '@tanstack/react-query'
import { Moon, ShieldCheck, Sun } from 'lucide-react'
import { useTheme } from 'next-themes'
import { Button } from '@/components/ui/button'
import { ModeIndicator } from '@/components/ModeIndicator'
import { applySession, authRequest, useSession } from '@/lib/session'

export function TopBar() {
  const { resolvedTheme, setTheme } = useTheme()
  const dark = resolvedTheme === 'dark'
  const client = useQueryClient()
  const user = useSession().data?.user
  const logout = async () => {
    const session = await authRequest('logout')
    applySession(client, session)
  }
  return (
    <header className="flex h-12 shrink-0 items-center gap-2 border-b px-4">
      <ShieldCheck className="size-5 text-primary" />
      <span className="font-semibold">VeriClaim</span>
      <div className="ml-auto flex items-center gap-2">
        {user && (
          <>
            <span className="text-sm text-muted-foreground">{user.name} ({{ client: 'assuré', agent: 'agent', reviewer: 'réviseur' }[user.role]})</span>
            <Button variant="outline" size="sm" onClick={logout}>Se déconnecter</Button>
          </>
        )}
        <ModeIndicator />
        <Button variant="ghost" size="icon" aria-label="Changer de thème" onClick={() => setTheme(dark ? 'light' : 'dark')}>
          {dark ? <Sun /> : <Moon />}
        </Button>
      </div>
    </header>
  )
}
