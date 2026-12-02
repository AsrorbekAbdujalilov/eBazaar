import { useQuery } from '@tanstack/react-query'
import { useEffect } from 'react'
import { Route, Routes } from 'react-router-dom'
import { api } from './api/client'
import type { User } from './api/types'
import { Layout } from './components/Layout'
import { RequireAuth, RequireRole } from './components/guards'
import CartPage from './pages/customer/CartPage'
import CheckoutPage from './pages/customer/CheckoutPage'
import HomePage from './pages/customer/HomePage'
import LoginPage from './pages/customer/LoginPage'
import OrderDetailPage from './pages/customer/OrderDetailPage'
import OrdersPage from './pages/customer/OrdersPage'
import PresetsPage from './pages/customer/PresetsPage'
import WorkerOrderPage from './pages/worker/WorkerOrderPage'
import WorkerPage from './pages/worker/WorkerPage'
import { useAuth } from './store/auth'

/** Keep the stored user fresh (role may change in admin) and adopt the saved language on first login. */
function useSyncUser() {
  const { access, setUser, logout } = useAuth()
  const q = useQuery({
    queryKey: ['me', access],
    enabled: !!access,
    queryFn: async () => (await api.get<User>('/auth/me/')).data,
    staleTime: 60_000,
  })
  useEffect(() => { if (q.data) setUser(q.data) }, [q.data, setUser])
  useEffect(() => { if (q.isError && (q.error as { response?: { status?: number } })?.response?.status === 401) logout() }, [q.isError, q.error, logout])
}

export default function App() {
  useSyncUser()
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<HomePage />} />
        <Route path="cart" element={<CartPage />} />
        <Route path="login" element={<LoginPage />} />
        <Route element={<RequireAuth />}>
          <Route path="checkout" element={<CheckoutPage />} />
          <Route path="orders" element={<OrdersPage />} />
          <Route path="orders/:id" element={<OrderDetailPage />} />
          <Route path="presets" element={<PresetsPage />} />
        </Route>
        <Route element={<RequireRole roles={['collector', 'courier', 'admin']} />}>
          <Route path="worker" element={<WorkerPage />} />
          <Route path="worker/orders/:id" element={<WorkerOrderPage />} />
        </Route>
        <Route path="*" element={<HomePage />} />
      </Route>
    </Routes>
  )
}
