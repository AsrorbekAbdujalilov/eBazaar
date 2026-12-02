import { useQuery } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router-dom'
import { api } from '../../api/client'
import type { OrderListItem } from '../../api/types'
import { Spinner } from '../../components/Spinner'
import { StatusBadge } from '../../components/StatusBadge'
import { fmtDate, fmtTime, formatPrice } from '../../lib/format'
import { useLanguage } from '../../store/language'

export default function OrdersPage() {
  const { t } = useTranslation()
  const lang = useLanguage((s) => s.language)
  const { data, isLoading } = useQuery({
    queryKey: ['orders'],
    queryFn: async () => (await api.get<OrderListItem[]>('/orders/')).data,
    refetchInterval: 20_000,
  })
  if (isLoading) return <Spinner />
  return (
    <div className="mx-auto max-w-2xl space-y-3">
      <h1 className="text-2xl font-bold">{t('orders.title')}</h1>
      {!data?.length && (
        <div className="py-12 text-center text-stone-500">
          <div className="text-5xl">📦</div>
          <p className="mt-2">{t('orders.empty')}</p>
          <Link to="/" className="btn-primary mt-4">{t('cart.startShopping')}</Link>
        </div>
      )}
      {data?.map((o) => (
        <Link key={o.id} to={`/orders/${o.id}`} className="card block p-4 hover:border-brand-500">
          <div className="flex items-center justify-between">
            <b>{t('orders.number', { id: o.id })}</b>
            <StatusBadge status={o.status} />
          </div>
          <div className="mt-2 flex justify-between text-sm text-stone-600">
            <span>🕒 {fmtDate(o.delivery_slot_start, lang)}, {fmtTime(o.delivery_slot_start)}–{fmtTime(o.delivery_slot_end)}</span>
            <span className="font-semibold text-stone-900">{formatPrice(o.total)} {t('common.currency')}</span>
          </div>
          <div className="text-xs text-stone-400">{t('orders.itemsCount', { n: o.items_count })}</div>
        </Link>
      ))}
    </div>
  )
}
