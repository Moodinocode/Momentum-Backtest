export function KpiCard({ label, value, sub, tone = 'neutral' }) {
  const subColor =
    tone === 'pos' ? 'text-pos' : tone === 'neg' ? 'text-neg' : 'text-ink-subtle'
  return (
    <div className="rounded-[12px] bg-surface border border-border px-5 py-4">
      <div className="text-[12px] uppercase tracking-wide text-ink-subtle">{label}</div>
      <div className="mt-1 text-[28px] font-semibold text-ink font-mono tabular-nums">
        {value}
      </div>
      {sub && <div className={`mt-1 text-[13px] ${subColor}`}>{sub}</div>}
    </div>
  )
}
