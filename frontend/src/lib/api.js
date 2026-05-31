// Real API client. Vite dev server proxies /api/* to http://localhost:8000.

const j = async (path) => {
  const r = await fetch(path)
  if (!r.ok) throw new Error(`${r.status} ${r.statusText} — ${path}`)
  return r.json()
}

export const api = {
  health:           () => j('/api/health'),
  summary:          () => j('/api/summary'),
  runs:             () => j('/api/runs'),
  equityCurve:      () => j('/api/equity-curve'),
  positions:        () => j('/api/positions'),
  costs:            () => j('/api/costs'),
  signals:          (runId) => j(`/api/signals/${runId}`),
  signalHistory:    (top = 5) => j(`/api/signal-history?top=${top}`),
  latestAllocation: () => j('/api/latest-allocation'),
}
