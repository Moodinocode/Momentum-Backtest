import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { Layout } from './components/Layout'
import Performance from './pages/Performance'
import Positions from './pages/Positions'
import Costs from './pages/Costs'
import Signals from './pages/Signals'
import RawData from './pages/RawData'

const qc = new QueryClient({
  defaultOptions: {
    queries: { staleTime: 60_000, refetchOnWindowFocus: false, retry: 1 },
  },
})

export default function App() {
  return (
    <QueryClientProvider client={qc}>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route path="/" element={<Performance />} />
            <Route path="/positions" element={<Positions />} />
            <Route path="/costs" element={<Costs />} />
            <Route path="/signals" element={<Signals />} />
            <Route path="/data" element={<RawData />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  )
}
