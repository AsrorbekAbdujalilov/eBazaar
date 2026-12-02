import { useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import type { Lang } from '../api/types'
import { useCart } from '../features/cart/hooks'
import { useAuth } from '../store/auth'
import { LANGS, useLanguage } from '../store/language'

export function LangSwitcher() {
  const { language, setLanguage } = useLanguage()
  const user = useAuth((s) => s.user)
  const change = (l: Lang) => {
    setLanguage(l)
    if (user) api.patch('/auth/me/', { language: l }).catch(() => {})
  }
  return (
    <select value={language} onChange={(e) => change(e.target.value as Lang)} aria-label="Language"
      className="rounded-lg border border-stone-300 bg-white px-2 py-1.5 text-sm font-medium">
      {LANGS.map((l) => <option key={l.code} value={l.code}>{l.code.toUpperCase()}</option>)}
    </select>
  )
}

export function Layout() {
  const { t } = useTranslation()
  const { user, logout } = useAuth()
  const qc = useQueryClient()
  const nav = useNavigate()
  const { data: cart } = useCart()
  const count = cart?.items.length ?? 0
  const isWorker = user && ['collector', 'courier', 'admin'].includes(user.role)

  const doLogout = () => {
    logout()
    qc.clear()
    nav('/')
  }
  const tab = ({ isActive }: { isActive: boolean }) =>
    `flex flex-1 flex-col items-center gap-0.5 py-2 text-xs font-medium ${isActive ? 'text-brand-700' : 'text-stone-500'}`
  const link = ({ isActive }: { isActive: boolean }) =>
    `rounded-lg px-3 py-2 text-sm font-medium ${isActive ? 'bg-brand-50 text-brand-700' : 'text-stone-600 hover:bg-stone-100'}`

  return (
    <div className="flex min-h-screen flex-col pb-16 md:pb-0">
      <header className="sticky top-0 z-30 border-b border-stone-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center gap-3 px-4 py-3">
          <Link to="/" className="flex items-center gap-2 text-lg font-extrabold text-brand-700">🧺 <span>{t('app.name')}</span></Link>
          <nav className="ml-4 hidden items-center gap-1 md:flex">
            <NavLink to="/" end className={link}>{t('nav.catalog')}</NavLink>
            {user && <NavLink to="/orders" className={link}>{t('nav.orders')}</NavLink>}
            {user && <NavLink to="/presets" className={link}>{t('nav.presets')}</NavLink>}
            {isWorker && <NavLink to="/worker" className={link}>{t('nav.worker')}</NavLink>}
          </nav>
          <div className="ml-auto flex items-center gap-2">
            <LangSwitcher />
            <Link to="/cart" className="btn-outline relative !px-3" aria-label={t('nav.cart')}>
              🛒
              {count > 0 && <span className="absolute -right-1.5 -top-1.5 rounded-full bg-brand-600 px-1.5 text-xs font-bold text-white">{count}</span>}
            </Link>
            {user ? (
              <button className="btn-outline hidden md:inline-flex" onClick={doLogout}>{t('auth.logout')}</button>
            ) : (
              <Link to="/login" className="btn-primary">{t('auth.login')}</Link>
            )}
          </div>
        </div>
      </header>
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-5"><Outlet /></main>
      <nav className="fixed inset-x-0 bottom-0 z-30 flex border-t border-stone-200 bg-white pb-[env(safe-area-inset-bottom)] md:hidden">
        <NavLink to="/" end className={tab}><span className="text-xl">🏪</span>{t('nav.catalog')}</NavLink>
        <NavLink to="/cart" className={tab}><span className="text-xl">🛒</span>{t('nav.cart')}</NavLink>
        {user && <NavLink to="/orders" className={tab}><span className="text-xl">📦</span>{t('nav.orders')}</NavLink>}
        {user && <NavLink to="/presets" className={tab}><span className="text-xl">⭐</span>{t('nav.presets')}</NavLink>}
        {isWorker && <NavLink to="/worker" className={tab}><span className="text-xl">🚚</span>{t('nav.worker')}</NavLink>}
        {user && <button className={tab({ isActive: false })} onClick={doLogout}><span className="text-xl">🚪</span>{t('auth.logout')}</button>}
      </nav>
    </div>
  )
}
