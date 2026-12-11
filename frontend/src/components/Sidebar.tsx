import { BarChart3, FilePlus2, Inbox, ScrollText } from 'lucide-react'
import { NavLink } from 'react-router-dom'
import { useSession } from '@/lib/session'
import { cn } from '@/lib/utils'

const LINKS = [
  { to: '/', label: "File d'attente", icon: Inbox },
  { to: '/claims/new', label: 'Nouveau dossier', icon: FilePlus2 },
  { to: '/analytics', label: 'Analytique', icon: BarChart3 },
  { to: '/clauses', label: 'Clauses', icon: ScrollText },
]

export function Sidebar() {
  const client = useSession().data?.user?.role === 'client'
  const links = client
    ? LINKS.filter((l) => l.to !== '/analytics').map((l) => (l.to === '/' ? { ...l, label: 'Mes dossiers' } : l))
    : LINKS
  return (
    <nav className="flex shrink-0 gap-1 overflow-x-auto border-b p-2 md:w-52 md:flex-col md:border-r md:border-b-0 md:p-3">
      {links.map(({ to, label, icon: Icon }) => (
        <NavLink
          key={to}
          to={to}
          end
          className={({ isActive }) =>
            cn('flex items-center gap-2 rounded-md px-3 py-2 text-sm whitespace-nowrap',
              isActive ? 'bg-primary/10 font-medium text-primary' : 'text-muted-foreground hover:bg-muted')
          }
        >
          <Icon className="size-4" />
          {label}
        </NavLink>
      ))}
    </nav>
  )
}
