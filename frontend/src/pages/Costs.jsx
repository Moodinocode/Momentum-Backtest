import { useQuery } from '@tanstack/react-query'
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Legend,
} from 'recharts'
import { PageHeader } from '../components/PageHeader'
import { Card } from '../components/Card'
import { KpiCard } from '../components/KpiCard'
import { StateWrapper } from '../components/StateWrapper'
import { api } from '../lib/api'

const usd = (n) => `$${Number(n).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`

const COST_TYPES = ['commission', 'sec_fee', 'finra_taf', 'fx', 'exchange_fee']
const COST_COLORS = {
  commission: 'var(--color-accent)',
  fx: 'var(--color-mint)',
  sec_fee: '#c4b5fd',
  finra_taf: '#bbf7d0',
  exchange_fee: '#8b5cf6',
}

export default function Costs() {
  const costsQ = useQuery({ queryKey: ['costs'], queryFn: api.costs })
  const sumQ   = useQuery({ queryKey: ['summary'], queryFn: api.summary })
  const rows = costsQ.data || []

  // sum every numeric column except the keys
  const totals = COST_TYPES.reduce((acc, type) => {
    acc[type] = rows.reduce((s, r) => s + (Number(r[type]) || 0), 0)
    return acc
  }, {})
  const totalFees = Object.values(totals).reduce((a, b) => a + b, 0)
  const drag = sumQ.data?.total_invested > 0 ? totalFees / sumQ.data.total_invested : 0

  return (
    <>
      <PageHeader
        title="Cost analysis"
        subtitle="Fees by type, over time. Empty until live trades flow."
      />

      <section className="px-8 grid grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard label="Total fees" value={usd(totalFees)} sub={`${(drag * 100).toFixed(2)}% of invested`} />
        <KpiCard label="Commission" value={usd(totals.commission)} sub="majority cost" />
        <KpiCard label="FX" value={usd(totals.fx)} sub="$2 per conversion" />
        <KpiCard label="Avg fee / run" value={rows.length ? usd(totalFees / rows.length) : '—'} sub={`${rows.length} runs`} />
      </section>

      <section className="px-8 mt-6">
        <Card title="Fees per run">
          <StateWrapper
            isLoading={costsQ.isLoading}
            error={costsQ.error}
            empty={!costsQ.isLoading && rows.length === 0}
            emptyMsg="No cost data yet — fees appear after live fills."
          >
            <div className="h-[320px] -ml-2">
              <ResponsiveContainer>
                <BarChart data={rows} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                  <CartesianGrid stroke="var(--color-border)" strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="date" stroke="var(--color-ink-subtle)" fontSize={11} tickLine={false} axisLine={false} />
                  <YAxis stroke="var(--color-ink-subtle)" fontSize={11} tickLine={false} axisLine={false} tickFormatter={(v) => `$${v}`} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'white', border: '1px solid var(--color-border)',
                      borderRadius: 8, fontSize: 12,
                    }}
                    formatter={(v) => usd(v)}
                  />
                  <Legend wrapperStyle={{ fontSize: 12, paddingTop: 8 }} iconType="circle" />
                  {COST_TYPES.filter(t => totals[t] > 0).map((t, i, arr) => (
                    <Bar
                      key={t}
                      dataKey={t}
                      stackId="a"
                      fill={COST_COLORS[t]}
                      name={t}
                      radius={i === arr.length - 1 ? [4, 4, 0, 0] : [0, 0, 0, 0]}
                    />
                  ))}
                </BarChart>
              </ResponsiveContainer>
            </div>
          </StateWrapper>
        </Card>
      </section>
    </>
  )
}
