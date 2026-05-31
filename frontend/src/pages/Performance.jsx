import { useQuery } from '@tanstack/react-query'
import {
  AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
  LineChart, Line, Legend,
} from 'recharts'
import { PageHeader } from '../components/PageHeader'
import { Card } from '../components/Card'
import { KpiCard } from '../components/KpiCard'
import { StateWrapper } from '../components/StateWrapper'
import { api } from '../lib/api'

const pct = (n) => `${(n * 100).toFixed(2)}%`
const usd = (n) => `$${Number(n).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`

function Diamond({ cx, cy, fill }) {
  if (cx == null || cy == null) return null
  return (
    <g transform={`translate(${cx}, ${cy}) rotate(45)`}>
      <rect x={-5} y={-5} width={10} height={10} fill={fill} stroke="white" strokeWidth={1.5} />
    </g>
  )
}

const tooltipStyle = {
  backgroundColor: 'white',
  border: '1px solid var(--color-border)',
  borderRadius: 8,
  fontSize: 12,
  boxShadow: '0 4px 12px rgba(15,23,42,0.08)',
}

export default function Performance() {
  const summaryQ = useQuery({ queryKey: ['summary'], queryFn: api.summary })
  const eqQ      = useQuery({ queryKey: ['equity'], queryFn: api.equityCurve })

  const s = summaryQ.data
  const eq = eqQ.data || []

  return (
    <>
      <PageHeader
        title="Performance"
        subtitle="Strategy equity curve, cumulative invested capital, and benchmark comparison."
      />

      <section className="px-8 grid grid-cols-2 lg:grid-cols-4 gap-4">
        {summaryQ.isLoading || !s ? (
          <>{[0, 1, 2, 3].map(i => <div key={i} className="h-[88px] rounded-[12px] bg-surface border border-border animate-pulse" />)}</>
        ) : (
          <>
            <KpiCard label="Total invested" value={usd(s.total_invested)} sub={`across ${s.n_runs} run${s.n_runs === 1 ? '' : 's'}`} />
            <KpiCard
              label="Current value"
              value={usd(s.current_value)}
              sub={`${s.pnl >= 0 ? '+' : ''}${usd(s.pnl)}`}
              tone={s.pnl >= 0 ? 'pos' : 'neg'}
            />
            <KpiCard label="Return" value={pct(s.return_pct)} tone={s.return_pct >= 0 ? 'pos' : 'neg'} />
            <KpiCard label="Unique tickers" value={s.n_unique_tickers} sub="held over period" />
          </>
        )}
      </section>

      <section className="px-8 mt-6">
        <Card title="Backtest equity curve">
          <StateWrapper
            isLoading={eqQ.isLoading}
            error={eqQ.error}
            empty={!eqQ.isLoading && eq.length === 0}
            emptyMsg="No equity curve data yet."
          >
            <div className="h-[360px] -ml-2">
              <ResponsiveContainer>
                <LineChart data={eq} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                  <CartesianGrid stroke="var(--color-border)" strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="date" stroke="var(--color-ink-subtle)" fontSize={11} tickLine={false} axisLine={false} minTickGap={32} />
                  <YAxis stroke="var(--color-ink-subtle)" fontSize={11} tickLine={false} axisLine={false} tickFormatter={(v) => `${v.toFixed(1)}x`} />
                  <Tooltip contentStyle={tooltipStyle} formatter={(v) => `${Number(v).toFixed(3)}x`} />
                  <Legend wrapperStyle={{ fontSize: 12, paddingTop: 8 }} iconType="circle" />
                  <Line type="monotone" dataKey="Halal Momentum"   stroke="var(--color-accent-strong)" strokeWidth={2.5} dot={false} activeDot={<Diamond fill="var(--color-accent-strong)" />} />
                  <Line type="monotone" dataKey="Halal Buy & Hold" stroke="var(--color-mint-strong)"   strokeWidth={2}   dot={false} />
                  <Line type="monotone" dataKey="SPY"              stroke="var(--color-ink-subtle)"    strokeWidth={2}   dot={false} strokeDasharray="4 4" />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </StateWrapper>
        </Card>
      </section>
    </>
  )
}
