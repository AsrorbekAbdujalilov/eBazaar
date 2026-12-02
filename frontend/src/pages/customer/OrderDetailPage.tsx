import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useParams } from 'react-router-dom'
import { api, errorMessage } from '../../api/client'
import type { Order } from '../../api/types'
import { Spinner } from '../../components/Spinner'
import { useToast } from '../../components/Toast'
import { OrderProgress } from '../../features/orders/OrderProgress'
import { fmtDate, fmtTime, formatPrice, trimQty } from '../../lib/format'
import { useSocket } from '../../lib/ws'
import { useLanguage } from '../../store/language'

const itemIcon = { todo: '⬜', collected: '✅', unavailable: '🚫' } as const

export default function OrderDetailPage() {
  const { t } = useTranslation()
  const { id } = useParams()
  const lang = useLanguage((s) => s.language)
  const toast = useToast()
  const qc = useQueryClient()
  const [naming, setNaming] = useState(false)
  const [name, setName] = useState('')

  // Any event => refetch the authoritative order (cheap, and keeps names/totals consistent)
  const connected = useSocket(`/ws/orders/${id}/`, () => {
    void qc.invalidateQueries({ queryKey: ['order', id] })
    void qc.invalidateQueries({ queryKey: ['orders'] })
  })

  const order = useQuery({
    queryKey: ['order', id, lang],
    queryFn: async () => (await api.get<Order>(`/orders/${id}/`)).data,
    // polling fallback: only while the socket is down
    refetchInterval: () => (connected ? false : 5000),
  })
  const cancel = useMutation({
    mutationFn: async () => (await api.post<Order>(`/orders/${id}/cancel/`)).data,
    onSuccess: () => { void qc.invalidateQueries({ queryKey: ['order', id] }); void qc.invalidateQueries({ queryKey: ['orders'] }) },
    onError: (e) => toast(errorMessage(e, t('common.error')), 'error'),
  })

  const saveTemplate = async () => {
    try {
      await api.post(`/presets/from-order/${id}/`, { name: name.trim() })
      await qc.invalidateQueries({ queryKey: ['presets'] })
      toast(t('presets.saved'), 'success')
      setNaming(false)
    } catch (e) { toast(errorMessage(e, t('common.error')), 'error') }
  }

  if (order.isLoading) return <Spinner />
  const o = order.data
  if (!o) return <p className="py-10 text-center text-stone-500">{t('orders.notFound')}</p>
  const done = o.items.filter((i) => i.status !== 'todo').length

  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">{t('orders.number', { id: o.id })}</h1>
        <span className={`flex items-center gap-1.5 text-xs ${connected ? 'text-brand-700' : 'text-stone-400'}`}>
          <span className={`h-2 w-2 rounded-full ${connected ? 'animate-pulse bg-brand-500' : 'bg-stone-300'}`} />
          {connected ? t('orders.live') : t('orders.offline')}
        </span>
      </div>

      <div className="card p-4"><OrderProgress status={o.status} /></div>

      <div className="card space-y-1 p-4 text-sm">
        <div>🕒 {fmtDate(o.delivery_slot_start, lang)}, {fmtTime(o.delivery_slot_start)}–{fmtTime(o.delivery_slot_end)}</div>
        <div>📍 {o.address_text}</div>
        <div>{o.payment_method === 'cash' ? '💵' : '💳'} {t(`checkout.pay_${o.payment_method}`)}</div>
        {o.comment && <div>💬 {o.comment}</div>}
        {o.collector_name && o.status === 'collecting' && <div>🧺 {t('orders.collector')}: {o.collector_name}</div>}
        {o.courier_name && ['delivering', 'delivered'].includes(o.status) && (
          <div>🚚 {t('orders.courier')}: {o.courier_name} {o.courier_phone && <a className="text-brand-700 underline" href={`tel:${o.courier_phone}`}>{o.courier_phone}</a>}</div>
        )}
      </div>

      <div className="card">
        <div className="flex items-center justify-between border-b border-stone-100 p-3">
          <h2 className="font-bold">{t('orders.checklist')}</h2>
          {['collecting', 'pending'].includes(o.status) && <span className="text-sm text-stone-500">{done}/{o.items.length}</span>}
        </div>
        <ul className="divide-y divide-stone-100">
          {o.items.map((it) => (
            <li key={it.id} className={`flex items-center gap-3 p-3 ${it.status === 'unavailable' ? 'bg-red-50' : ''}`}>
              <span className="text-xl">{itemIcon[it.status]}</span>
              <div className="min-w-0 flex-1">
                <div className={`font-medium ${it.status === 'unavailable' ? 'text-stone-400 line-through' : ''}`}>{it.emoji} {it.name}</div>
                <div className="text-xs text-stone-500">{trimQty(it.quantity)} {t(`units.${it.unit}`)} × {formatPrice(it.unit_price)}</div>
                {it.status === 'unavailable' && <div className="text-xs font-semibold text-red-600">{t('orders.unavailable')}</div>}
              </div>
              <div className={`font-semibold tabular-nums ${it.status === 'unavailable' ? 'text-stone-300 line-through' : ''}`}>{formatPrice(it.line_total)}</div>
            </li>
          ))}
        </ul>
        <div className="space-y-1 border-t border-stone-100 p-3 text-sm">
          {o.delivery_fee > 0 && <div className="flex justify-between"><span>{t('checkout.delivery')}</span><span>{formatPrice(o.delivery_fee)}</span></div>}
          <div className="flex justify-between text-lg font-bold"><span>{t('cart.total')}</span><span>{formatPrice(o.total)} {t('common.currency')}</span></div>
        </div>
      </div>

      <div className="flex flex-wrap gap-2">
        {o.status === 'pending' && (
          <button className="btn-danger" disabled={cancel.isPending} onClick={() => confirm(t('orders.cancelConfirm')) && cancel.mutate()}>{t('orders.cancel')}</button>
        )}
        {naming ? (
          <div className="flex w-full gap-2">
            <input className="input" placeholder={t('presets.namePlaceholder')} value={name} onChange={(e) => setName(e.target.value)} />
            <button className="btn-primary" disabled={!name.trim()} onClick={saveTemplate}>{t('common.save')}</button>
          </div>
        ) : (
          <button className="btn-outline" onClick={() => setNaming(true)}>⭐ {t('presets.saveFromOrder')}</button>
        )}
      </div>
    </div>
  )
}
