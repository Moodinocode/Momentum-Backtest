// Wraps content in consistent loading / empty / error visuals.
// Pass `empty` true when data resolved successfully but has no rows.
export function StateWrapper({ isLoading, error, empty, emptyMsg = 'No data yet.', children }) {
  if (isLoading) {
    return (
      <div className="h-[260px] grid place-items-center text-[13px] text-ink-subtle">
        <div className="flex items-center gap-2">
          <span className="size-2 rounded-full bg-accent animate-pulse" />
          Loading…
        </div>
      </div>
    )
  }
  if (error) {
    return (
      <div className="h-[260px] grid place-items-center text-center px-6">
        <div>
          <div className="text-[13px] font-medium text-neg">Failed to load.</div>
          <div className="text-[12px] text-ink-subtle mt-1">{String(error.message || error)}</div>
        </div>
      </div>
    )
  }
  if (empty) {
    return (
      <div className="h-[260px] grid place-items-center text-center px-6">
        <div>
          <div className="text-[13px] font-medium text-ink-muted">{emptyMsg}</div>
          <div className="text-[12px] text-ink-subtle mt-1">
            Run <code className="font-mono text-[11px] bg-canvas px-1 rounded">py -3 trading.py 100</code> to log a run.
          </div>
        </div>
      </div>
    )
  }
  return children
}
