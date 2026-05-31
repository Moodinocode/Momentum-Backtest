import { useQuery } from '@tanstack/react-query'
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip } from 'recharts'
import { PageHeader } from '../components/PageHeader'
import { Card } from '../components/Card'
import { StateWrapper } from '../components/StateWrapper'
import { api } from '../lib/api'

const usd = (n) => `$${Number(n).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
const pct = (n) => `${(n >= 0 ? '+' : '')}${(n * 100).toFixed(2)}%`

const palette = [
  '#a78bfa', '#86efac', '#8b5cf6', '#4ade80', '#c4b5fd',
  '#bbf7d0', '#7c3aed', '#22c55e', '#ddd6fe', '#a7f3d0',
]

export default function Positions() {
  const q = useQuery({ queryKey: ['positions'], queryFn: api.positions })
  const positions = q.data || []
  const totalValue = positions.reduce((s, p) => s + p.value_now, 0)

  return (
    <>
      <PageHeader
        title="Positions"
        subtitle="Aggregated holdings from all logged buys, marked to market."
      />

      <section className="px-8 grid grid-cols-1 lg:grid-cols-3 gap-4">
        <Card title="Holdings" className="lg:col-span-2">
          <StateWrapper
            isLoading={q.isLoading}
            error={q.error}
            empty={!q.isLoading && positions.length === 0}
          >
            <div className="overflow-x-auto -mx-1">
              <table className="w-full text-[13px]">
                <thead>
                  <tr className="text-left text-ink-subtle border-b border-border">
                    <th className="font-medium py-2 px-2">Ticker</th>
                    <th className="font-medium py-2 px-2 text-right">Shares</th>
                    <th className="font-medium py-2 px-2 text-right">Avg cost</th>
                    <th className="font-medium py-2 px-2 text-right">Price</th>
                    <th className="font-medium py-2 px-2 text-right">Value</th>
                    <th className="font-medium py-2 px-2 text-right">P/L</th>
                  </tr>
                </thead>
                <tbody className="font-mono tabular-nums">
                  {positions.map(p => (
                    <tr key={p.ticker} className="border-b border-border last:border-0 hover:bg-canvas">
                      <td className="py-2.5 px-2 font-sans font-medium text-ink">{p.ticker}</td>
                      <td className="py-2.5 px-2 text-right">{Number(p.shares).toFixed(2)}</td>
                      <td className="py-2.5 px-2 text-right text-ink-muted">{usd(p.avg_cost)}</td>
                      <td className="py-2.5 px-2 text-right">{usd(p.price_now)}</td>
                      <td className="py-2.5 px-2 text-right">{usd(p.value_now)}</td>
                      <td className={`py-2.5 px-2 text-right ${p.pnl >= 0 ? 'text-pos' : 'text-neg'}`}>
                        {pct(p.pnl_pct)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </StateWrapper>
        </Card>

        <Card title="Allocation">
          <StateWrapper
            isLoading={q.isLoading}
            error={q.error}
            empty={!q.isLoading && positions.length === 0}
          >
            <div className="relative h-[280px]">
              <ResponsiveContainer>
                <PieChart>
                  <Pie
                    data={positions}
                    dataKey="value_now"
                    nameKey="ticker"
                    innerRadius={55}
                    outerRadius={95}
                    paddingAngle={2}
                    stroke="white"
                    strokeWidth={2}
                  >
                    {positions.map((_, i) => (
                      <Cell key={i} fill={palette[i % palette.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'white', border: '1px solid var(--color-border)',
                      borderRadius: 8, fontSize: 12,
                    }}
                    formatter={(v) => usd(v)}
                  />
                </PieChart>
              </ResponsiveContainer>
              <div className="absolute inset-0 grid place-items-center pointer-events-none">
                <div className="text-center">
                  <div className="text-[11px] text-ink-subtle uppercase tracking-wide">Total</div>
                  <div className="text-[18px] font-semibold font-mono tabular-nums text-ink">
                    {usd(totalValue)}
                  </div>
                </div>
              </div>
            </div>
            <div className="mt-2 grid grid-cols-2 gap-x-3 gap-y-1.5 text-[12px]">
              {positions.slice(0, 8).map((p, i) => (
                <div key={p.ticker} className="flex items-center gap-2">
                  <span className="size-2 rounded-full shrink-0" style={{ background: palette[i % palette.length] }} />
                  <span className="text-ink-muted">{p.ticker}</span>
                  <span className="ml-auto font-mono tabular-nums text-ink-subtle">
                    {((p.value_now / totalValue) * 100).toFixed(1)}%
                  </span>
                </div>
              ))}
            </div>
          </StateWrapper>
        </Card>
      </section>
    </>
  )
}
