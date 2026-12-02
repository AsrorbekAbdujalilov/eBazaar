import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { Link, useParams } from 'react-router-dom'
import { api, errorMessage } from '../../api/client'
import type { ItemStatus, Order } from '../../api/types'
import { Spinner } from '../../components/Spinner'
import { StatusBadge } from '../../components/StatusBadge'
import { useToast } from '../../components/Toast'
import { fmtTime, formatPrice, trimQty } from '../../lib/format'
import { useSocket } from '../../lib/ws'
import { useAuth } from '../../store/auth'
import { useLanguage } from '../../store/language'

export default function WorkerOrderPage() {
  const { t } = useTranslation()
  const { id } = useParams()
  const role = useAuth((s) => s.user?.role)
  const lang = useLanguage((s) => s.language)
  const toast = useToast()
  const qc = useQueryClient()
  const key = ['order', id, lang]

  const connected = useSocket(`/ws/orders/${id}/`, () => void qc.invalidateQueries({ queryKey: ['order', id] }))
  const { data: o, isLoading } = useQuery({
    queryKey: key,
    queryFn: async () => (await api.get<Order>(`/orders/${id}/`)).data,
    refetchInterval: () => (connected ? false : 5000),
  })

  const afterAction = (order: Order) => {
    qc.setQueryData(key, order)
    void qc.invalidateQueries({ queryKey: ['worker'] })
  }
  const act = useMutation({
    mutationFn: async (path: string) => (await api.post<Order>(`/worker/orders/${id}/${path}/`)).data,
    onSuccess: afterAction,
    onError: (e) => toast(errorMessage(e, t('common.error')), 'error'),
  })
  const setItem = useMutation({
    mutationFn: async (v: { item: number; status: ItemStatus }) =>
      (await api.patch<Order>(`/worker/order-items/${v.item}/`, { status: v.status })).data,
    onSuccess: afterAction,
    onError: (e) => toast(errorMessage(e, t('common.error')), 'error'),
  })

  if (isLoading) return <Spinner />
  if (!o) return <p className="py-10 text-center text-stone-500">{t('orders.notFound')}</p>

  const isCollector = role === 'collector' || role === 'admin'
  const isCourier = role === 'courier' || role === 'admin'
  const todo = o.items.filter((i) => i.status === 'todo').length
  const done = o.items.length - todo
  const pct = Math.round((done / o.items.length) * 100)

  return (
    <div className="mx-auto max-w-2xl space-y-4 pb-24">
      <Link to="/worker" className="text-sm text-stone-500">← {t('common.back')}</Link>
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">{t('orders.number', { id: o.id })}</h1>
        <StatusBadge status={o.status} />
      </div>

      <div className="card space-y-1.5 p-4">
        <div>🕒 {fmtTime(o.delivery_slot_start)}–{fmtTime(o.delivery_slot_end)}</div>
        {(isCourier || o.status !== 'pending') && <div>📍 {o.address_text}</div>}
        {o.customer_phone && <div>📞 {o.customer_name} <a className="font-semibold text-brand-700 underline" href={`tel:${o.customer_phone}`}>{o.customer_phone}</a></div>}
        <div>{o.payment_method === 'cash' ? '💵' : '💳'} {t(`checkout.pay_${o.payment_method}`)} · <b>{formatPrice(o.total)} {t('common.currency')}</b></div>
        {o.comment && <div className="rounded-lg bg-amber-50 p-2 text-sm">💬 {o.comment}</div>}
      </div>

      {o.status === 'collecting' && (
        <div>
          <div className="mb-1 flex justify-between text-sm text-stone-600"><span>{t('worker.progress')}</span><span>{done}/{o.items.length}</span></div>
          <div className="h-3 overflow-hidden rounded-full bg-stone-200"><div className="h-full bg-brand-600 transition-all" style={{ width: `${pct}%` }} /></div>
        </div>
      )}

      <ul className="space-y-2">
        {o.items.map((it) => {
          const editable = o.status === 'collecting' && isCollector
          return (
            <li key={it.id} className={`card p-3 ${it.status === 'collected' ? 'border-brand-500 bg-brand-50' : it.status === 'unavailable' ? 'border-red-300 bg-red-50' : ''}`}>
              <div className="flex items-center justify-between gap-3">
                <div className="min-w-0">
                  <div className={`text-lg font-semibold ${it.status === 'unavailable' ? 'line-through text-stone-400' : ''}`}>{it.emoji} {it.name}</div>
                  <div className="text-base font-bold text-brand-700">{trimQty(it.quantity)} {t(`units.${it.unit}`)}</div>
                </div>
                <div className="text-2xl">{it.status === 'collected' ? '✅' : it.status === 'unavailable' ? '🚫' : ''}</div>
              </div>
              {editable && (
                <div className="mt-3 grid grid-cols-2 gap-2">
                  {it.status === 'todo' ? (
                    <>
                      <button className="btn-primary btn-lg" disabled={setItem.isPending} onClick={() => setItem.mutate({ item: it.id, status: 'collected' })}>✓ {t('worker.bought')}</button>
                      <button className="btn-outline btn-lg !text-red-700" disabled={setItem.isPending} onClick={() => setItem.mutate({ item: it.id, status: 'unavailable' })}>🚫 {t('worker.unavailable')}</button>
                    </>
                  ) : (
                    <button className="btn-outline btn-lg col-span-2" disabled={setItem.isPending} onClick={() => setItem.mutate({ item: it.id, status: 'todo' })}>↩ {t('worker.undo')}</button>
                  )}
                </div>
              )}
            </li>
          )
        })}
      </ul>

      <div className="fixed inset-x-0 bottom-0 z-20 border-t border-stone-200 bg-white p-3 pb-[max(0.75rem,env(safe-area-inset-bottom))]">
        <div className="mx-auto max-w-2xl">
          {o.status === 'pending' && isCollector && (
            <button className="btn-primary btn-lg w-full" disabled={act.isPending} onClick={() => act.mutate('claim-collect')}>🧺 {t('worker.claimCollect')}</button>
          )}
          {o.status === 'collecting' && isCollector && (
            <button className="btn-primary btn-lg w-full" disabled={act.isPending || todo > 0} onClick={() => act.mutate('ready')}>
              {todo > 0 ? t('worker.itemsLeft', { n: todo }) : `📦 ${t('worker.markReady')}`}
            </button>
          )}
          {o.status === 'ready_for_pickup' && isCourier && (
            <button className="btn-primary btn-lg w-full" disabled={act.isPending} onClick={() => act.mutate('claim-deliver')}>🚚 {t('worker.claimDeliver')}</button>
          )}
          {o.status === 'delivering' && isCourier && (
            <button className="btn-primary btn-lg w-full" disabled={act.isPending} onClick={() => act.mutate('delivered')}>✅ {t('worker.markDelivered')}</button>
          )}
          {['delivered', 'cancelled'].includes(o.status) && <p className="text-center text-stone-500">{t(`status.${o.status}`)}</p>}
        </div>
      </div>
    </div>
  )
}
