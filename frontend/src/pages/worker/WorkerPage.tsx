import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router-dom'
import { api } from '../../api/client'
import type { Order } from '../../api/types'
import { Spinner } from '../../components/Spinner'
import { StatusBadge } from '../../components/StatusBadge'
import { fmtTime, formatPrice } from '../../lib/format'
import { useSocket } from '../../lib/ws'
import { useAuth } from '../../store/auth'
import { useLanguage } from '../../store/language'

type Mode = 'collect' | 'deliver'

function Queue({ mode, tab }: { mode: Mode; tab: 'queue' | 'mine' }) {
  const { t } = useTranslation()
  const lang = useLanguage((s) => s.language)
  const { data, isLoading } = useQuery({
    queryKey: ['worker', mode, tab, lang],
    queryFn: async () => (await api.get<Order[]>(`/worker/${mode}/${tab}/`)).data,
    refetchInterval: 15_000, // safety net; the queue socket invalidates instantly
  })
  if (isLoading) return <Spinner />
  if (!data?.length) return <p className="py-12 text-center text-stone-500">{t(tab === 'queue' ? 'worker.queueEmpty' : 'worker.mineEmpty')}</p>
  return (
    <div className="space-y-3">
      {data.map((o) => (
        <Link key={o.id} to={`/worker/orders/${o.id}`} className="card block p-4 active:bg-stone-50">
          <div className="flex items-center justify-between">
            <span className="text-lg font-bold">{t('orders.number', { id: o.id })}</span>
            <StatusBadge status={o.status} />
          </div>
          <div className="mt-2 text-base">🕒 {fmtTime(o.delivery_slot_start)}–{fmtTime(o.delivery_slot_end)}</div>
          {mode === 'deliver' && <div className="mt-1 text-sm text-stone-600">📍 {o.address_text}</div>}
          <div className="mt-1 flex justify-between text-sm text-stone-500">
            <span>{t('orders.itemsCount', { n: o.items.length })}</span>
            <span className="font-semibold text-stone-800">{formatPrice(o.total)} {t('common.currency')}</span>
          </div>
        </Link>
      ))}
    </div>
  )
}

export default function WorkerPage() {
  const { t } = useTranslation()
  const role = useAuth((s) => s.user?.role)
  const qc = useQueryClient()
  const [mode, setMode] = useState<Mode>(role === 'courier' ? 'deliver' : 'collect')
  const [tab, setTab] = useState<'queue' | 'mine'>('queue')
  const connected = useSocket('/ws/worker/queue/', () => void qc.invalidateQueries({ queryKey: ['worker'] }))

  const seg = (active: boolean) => `flex-1 rounded-xl px-4 py-3.5 text-base font-semibold ${active ? 'bg-brand-600 text-white' : 'bg-white text-stone-700 border border-stone-300'}`
  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">{t('worker.title')}</h1>
        <span className={`flex items-center gap-1.5 text-xs ${connected ? 'text-brand-700' : 'text-stone-400'}`}>
          <span className={`h-2 w-2 rounded-full ${connected ? 'animate-pulse bg-brand-500' : 'bg-stone-300'}`} />
          {connected ? t('orders.live') : t('orders.offline')}
        </span>
      </div>
      {role === 'admin' && (
        <div className="flex gap-2">
          <button className={seg(mode === 'collect')} onClick={() => setMode('collect')}>🧺 {t('worker.collect')}</button>
          <button className={seg(mode === 'deliver')} onClick={() => setMode('deliver')}>🚚 {t('worker.deliver')}</button>
        </div>
      )}
      <div className="flex gap-2">
        <button className={seg(tab === 'queue')} onClick={() => setTab('queue')}>{t('worker.queue')}</button>
        <button className={seg(tab === 'mine')} onClick={() => setTab('mine')}>{t('worker.mine')}</button>
      </div>
      <Queue mode={mode} tab={tab} />
    </div>
  )
}
