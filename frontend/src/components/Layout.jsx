import { NavLink, Outlet } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  ChartLineUp,
  Briefcase,
  Coins,
  Pulse,
  Database,
} from '@phosphor-icons/react'
import { api } from '../lib/api'

const navItems = [
  { to: '/',          label: 'Performance', icon: ChartLineUp },
  { to: '/positions', label: 'Positions',   icon: Briefcase },
  { to: '/costs',     label: 'Costs',       icon: Coins },
  { to: '/signals',   label: 'Signals',     icon: Pulse },
  { to: '/data',      label: 'Raw data',    icon: Database },
]

export function Layout() {
  const healthQ = useQuery({
    queryKey: ['health'],
    queryFn: api.health,
    refetchInterval: 15_000,
    retry: false,
  })
  const online = healthQ.isSuccess
  return (
    <div className="min-h-screen flex">
      <aside className="w-[220px] shrink-0 border-r border-border bg-surface flex flex-col">
        <div className="px-5 py-5 border-b border-border">
          <div className="flex items-center gap-2">
            <div className="size-7 rounded-md bg-accent-soft grid place-items-center">
              <div className="size-3 rounded-sm bg-accent-strong" />
            </div>
            <div className="font-semibold text-ink text-[15px]">Halal Momentum</div>
          </div>
          <div className="text-[11px] text-ink-subtle mt-1 pl-9">Backtest dashboard</div>
        </div>

        <nav className="p-3 flex flex-col gap-0.5">
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                'flex items-center gap-2.5 px-3 py-2 rounded-md text-[14px] transition-colors ' +
                (isActive
                  ? 'bg-accent-soft text-accent-strong font-medium'
                  : 'text-ink-muted hover:bg-canvas hover:text-ink')
              }
            >
              <Icon size={16} weight="duotone" />
              {label}
            </NavLink>
          ))}
        </nav>

        <div className="mt-auto p-4 text-[11px] text-ink-subtle border-t border-border">
          <div className="flex items-center gap-2">
            <span className={`size-1.5 rounded-full ${online ? 'bg-pos' : 'bg-neg'}`} />
            <span className="text-ink-muted">
              Backend {online ? 'online' : healthQ.isLoading ? 'connecting…' : 'offline'}
            </span>
          </div>
          <div className="mt-1">Mode: <span className="text-ink-muted">dry-run</span></div>
        </div>
      </aside>

      <main className="flex-1 min-w-0">
        <Outlet />
      </main>
    </div>
  )
}
