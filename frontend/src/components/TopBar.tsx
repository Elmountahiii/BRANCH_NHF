import { Moon, ShieldCheck, Sun } from 'lucide-react'
import { useTheme } from 'next-themes'
import { Button } from '@/components/ui/button'
import { ModeIndicator } from '@/components/ModeIndicator'

export function TopBar() {
  const { resolvedTheme, setTheme } = useTheme()
  const dark = resolvedTheme === 'dark'
  return (
    <header className="flex h-12 shrink-0 items-center gap-2 border-b px-4">
      <ShieldCheck className="size-5 text-primary" />
      <span className="font-semibold">VeriClaim</span>
      <div className="ml-auto flex items-center gap-2">
        <ModeIndicator />
        <Button variant="ghost" size="icon" aria-label="Changer de thème" onClick={() => setTheme(dark ? 'light' : 'dark')}>
          {dark ? <Sun /> : <Moon />}
        </Button>
      </div>
    </header>
  )
}
