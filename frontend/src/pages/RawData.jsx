import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { PageHeader } from '../components/PageHeader'
import { Card } from '../components/Card'
import { StateWrapper } from '../components/StateWrapper'
import { api } from '../lib/api'

const fetchers = {
  runs:      api.runs,
  positions: api.positions,
  costs:     api.costs,
}

export default function RawData() {
  const [active, setActive] = useState('runs')
  const q = useQuery({ queryKey: [active], queryFn: fetchers[active] })

  const rows = q.data || []
  const cols = rows[0] ? Object.keys(rows[0]) : []

  return (
    <>
      <PageHeader
        title="Raw data"
        subtitle="Direct table browser — the fallback when the chart pages don't answer your question."
      />

      <section className="px-8">
        <div className="flex gap-1 mb-4">
          {Object.keys(fetchers).map(name => (
            <button
              key={name}
              onClick={() => setActive(name)}
              className={
                'px-3 py-1.5 rounded-md text-[13px] transition-colors ' +
                (active === name
                  ? 'bg-accent-soft text-accent-strong font-medium'
                  : 'text-ink-muted hover:bg-surface')
              }
            >
              {name}
            </button>
          ))}
        </div>

        <Card>
          <StateWrapper
            isLoading={q.isLoading}
            error={q.error}
            empty={!q.isLoading && rows.length === 0}
            emptyMsg={`No rows in ${active}.`}
          >
            <div className="overflow-x-auto -mx-1">
              <table className="w-full text-[12px]">
                <thead>
                  <tr className="text-left text-ink-subtle border-b border-border">
                    {cols.map(c => (
                      <th key={c} className="font-medium py-2 px-2 whitespace-nowrap">{c}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="font-mono tabular-nums">
                  {rows.map((r, i) => (
                    <tr key={i} className="border-b border-border last:border-0 hover:bg-canvas">
                      {cols.map(c => (
                        <td key={c} className="py-2 px-2 whitespace-nowrap">
                          {typeof r[c] === 'number' ? r[c].toLocaleString() : String(r[c] ?? '')}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </StateWrapper>
        </Card>
      </section>
    </>
  )
}
