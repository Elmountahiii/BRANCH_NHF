import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { AppLayout } from '@/components/AppLayout'
import { AuthGate } from '@/components/AuthGate'
import AnalyticsPage from '@/pages/AnalyticsPage'
import ClausesPage from '@/pages/ClausesPage'
import NewClaimPage from '@/pages/NewClaimPage'
import QueuePage from '@/pages/QueuePage'
import WorkspacePage from '@/pages/WorkspacePage'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AuthGate><AppLayout /></AuthGate>}>
          <Route index element={<QueuePage />} />
          <Route path="claims/new" element={<NewClaimPage />} />
          <Route path="claims/:id" element={<WorkspacePage />} />
          <Route path="analytics" element={<AnalyticsPage />} />
          <Route path="clauses" element={<ClausesPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
