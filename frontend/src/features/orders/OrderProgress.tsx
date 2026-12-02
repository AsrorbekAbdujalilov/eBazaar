import { useTranslation } from 'react-i18next'
import type { OrderStatus } from '../../api/types'

const STEPS: OrderStatus[] = ['pending', 'collecting', 'ready_for_pickup', 'delivering', 'delivered']

export function OrderProgress({ status }: { status: OrderStatus }) {
  const { t } = useTranslation()
  if (status === 'cancelled') return <div className="rounded-xl bg-stone-100 p-3 text-center font-semibold text-stone-600">❌ {t('status.cancelled')}</div>
  const cur = STEPS.indexOf(status)
  return (
    <ol className="flex items-start">
      {STEPS.map((s, i) => (
        <li key={s} className="flex flex-1 flex-col items-center text-center">
          <div className="flex w-full items-center">
            <div className={`h-1 flex-1 ${i === 0 ? 'invisible' : i <= cur ? 'bg-brand-600' : 'bg-stone-200'}`} />
            <div className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-xs font-bold ${i < cur ? 'bg-brand-600 text-white' : i === cur ? 'bg-brand-600 text-white ring-4 ring-brand-100' : 'bg-stone-200 text-stone-500'}`}>
              {i < cur ? '✓' : i + 1}
            </div>
            <div className={`h-1 flex-1 ${i === STEPS.length - 1 ? 'invisible' : i < cur ? 'bg-brand-600' : 'bg-stone-200'}`} />
          </div>
          <span className={`mt-1 px-0.5 text-[11px] leading-tight ${i === cur ? 'font-bold text-brand-700' : 'text-stone-500'}`}>{t(`status.${s}`)}</span>
        </li>
      ))}
    </ol>
  )
}
