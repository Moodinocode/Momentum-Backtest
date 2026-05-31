import { useMemo, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import {
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Legend,
} from 'recharts'
import { PageHeader } from '../components/PageHeader'
import { Card } from '../components/Card'
import { StateWrapper } from '../components/StateWrapper'
import { api } from '../lib/api'

const palette = ['#a78bfa', '#86efac', '#8b5cf6', '#4ade80', '#c4b5fd', '#bbf7d0', '#7c3aed']

export default function Signals() {
  const [top, setTop] = useState(5)
  const histQ  = useQuery({ queryKey: ['signal-history', top], queryFn: () => api.signalHistory(top) })
  const latQ   = useQuery({ queryKey: ['latest-allocation'], queryFn: api.latestAllocation })

  const series = histQ.data || []
  const latest = latQ.data || []

  const chartData = useMemo(() => {
    if (!series.length) return []
    const allDates = new Set()
    series.forEach(s => s.series.forEach(p => allDates.add(p.date)))
    const dates = [...allDates].sort()
    return dates.map(date => {
      const row = { date }
      series.forEach(s => {
        const point = s.series.find(p => p.date === date)
        row[s.ticker] = point ? point.momentum : null
      })
      return row
    })
  }, [series])

  return (
    <>
      <PageHeader
        title="Signal history"
        subtitle="12-1 momentum score over time for the most-picked tickers, plus the latest ranking."
        action={
          <div className="flex items-center gap-2 text-[12px]">
            <span className="text-ink-subtle">Show top</span>
            {[3, 5, 7, 10].map(n => (
              <button
                key={n}
                onClick={() => setTop(n)}
                className={
                  'px-2.5 py-1 rounded-md transition-colors ' +
                  (n === top
                    ? 'bg-accent-soft text-accent-strong font-medium'
                    : 'text-ink-muted hover:bg-surface')
                }
              >
                {n}
              </button>
            ))}
          </div>
        }
      />

      <section className="px-8 grid grid-cols-1 lg:grid-cols-3 gap-4">
        <Card title="Momentum score over time" className="lg:col-span-2">
          <StateWrapper
            isLoading={histQ.isLoading}
            error={histQ.error}
            empty={!histQ.isLoading && series.length === 0}
            emptyMsg="No signal history yet."
          >
            <div className="h-[360px] -ml-2">
              <ResponsiveContainer>
                <LineChart data={chartData} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                  <CartesianGrid stroke="var(--color-border)" strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="date" stroke="var(--color-ink-subtle)" fontSize={11} tickLine={false} axisLine={false} minTickGap={32} />
                  <YAxis stroke="var(--color-ink-subtle)" fontSize={11} tickLine={false} axisLine={false} />
                  <Tooltip contentStyle={{ backgroundColor: 'white', border: '1px solid var(--color-border)', borderRadius: 8, fontSize: 12 }} />
                  <Legend wrapperStyle={{ fontSize: 12, paddingTop: 8 }} iconType="circle" />
                  {series.map((s, i) => (
                    <Line key={s.ticker} type="monotone" dataKey={s.ticker} stroke={palette[i % palette.length]} strokeWidth={2}
                          dot={{ r: 3, fill: palette[i % palette.length], strokeWidth: 0 }} connectNulls />
                  ))}
                </LineChart>
              </ResponsiveContainer>
            </div>
          </StateWrapper>
        </Card>

        <Card title="Latest picks">
          <StateWrapper
            isLoading={latQ.isLoading}
            error={latQ.error}
            empty={!latQ.isLoading && latest.length === 0}
            emptyMsg="No latest signal available."
          >
            <table className="w-full text-[13px]">
              <thead>
                <tr className="text-left text-ink-subtle border-b border-border">
                  <th className="font-medium py-2 px-2 w-8">#</th>
                  <th className="font-medium py-2 px-2">Ticker</th>
                  <th className="font-medium py-2 px-2 text-right">Momentum</th>
                </tr>
              </thead>
              <tbody className="font-mono tabular-nums">
                {latest.map(p => (
                  <tr key={p.ticker} className="border-b border-border last:border-0 hover:bg-canvas">
                    <td className="py-2 px-2 text-ink-subtle">{p.rank}</td>
                    <td className="py-2 px-2 font-sans font-medium text-ink">{p.ticker}</td>
                    <td className="py-2 px-2 text-right text-ink">
                      {(p.momentum * 100).toFixed(1)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </StateWrapper>
        </Card>
      </section>
    </>
  )
}
