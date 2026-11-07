import { BrowserRouter, Route, Routes } from 'react-router'
import { Layout } from './components/Layout.tsx'
import { ArchitecturePage } from './pages/ArchitecturePage.tsx'
import { DataQualityPage } from './pages/DataQualityPage.tsx'
import { EmailsPage } from './pages/EmailsPage.tsx'
import { KpisPage } from './pages/KpisPage.tsx'
import { OrderPage } from './pages/OrderPage.tsx'
import { OrdersPage } from './pages/OrdersPage.tsx'
import { OutboxPage } from './pages/OutboxPage.tsx'
import { OverviewPage } from './pages/OverviewPage.tsx'
import { TaskPage } from './pages/TaskPage.tsx'
import { TasksPage } from './pages/TasksPage.tsx'
import { MarketProvider } from './state/MarketProvider.tsx'

export default function App() {
  return (
    <MarketProvider>
        <BrowserRouter>
          <Routes>
            <Route element={<Layout />}>
              <Route index element={<OverviewPage />} />
              <Route path="tasks" element={<TasksPage />} />
              <Route path="tasks/:orderId" element={<TaskPage />} />
              <Route path="orders" element={<OrdersPage />} />
              <Route path="orders/:orderId" element={<OrderPage />} />
              <Route path="emails" element={<EmailsPage />} />
              <Route path="emails/:emailId" element={<EmailsPage />} />
              <Route path="outbox" element={<OutboxPage />} />
              <Route path="kpis" element={<KpisPage />} />
              <Route path="data-quality" element={<DataQualityPage />} />
              <Route path="architecture" element={<ArchitecturePage />} />
            </Route>
          </Routes>
        </BrowserRouter>
    </MarketProvider>
  )
}
