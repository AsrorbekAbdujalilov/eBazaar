import { useTranslation } from 'react-i18next'
import type { OrderStatus } from '../api/types'

const colors: Record<OrderStatus, string> = {
  pending: 'bg-amber-100 text-amber-800',
  collecting: 'bg-blue-100 text-blue-800',
  ready_for_pickup: 'bg-indigo-100 text-indigo-800',
  delivering: 'bg-purple-100 text-purple-800',
  delivered: 'bg-brand-100 text-brand-900',
  cancelled: 'bg-stone-200 text-stone-600',
}

export function StatusBadge({ status }: { status: OrderStatus }) {
  const { t } = useTranslation()
  return <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${colors[status]}`}>{t(`status.${status}`)}</span>
}
