import { useTranslation } from 'react-i18next'
import type { Product } from '../api/types'
import { addQty, trimQty } from '../lib/format'

interface Props {
  product: Pick<Product, 'unit' | 'step' | 'min_qty'>
  value: string | number
  onChange: (qty: number) => void
  onRemove?: () => void
  busy?: boolean
}

/** Respects the product's step and min_qty; shows the unit (e.g. "1.5 kg"). */
export function QtyStepper({ product, value, onChange, onRemove, busy }: Props) {
  const { t } = useTranslation()
  const step = parseFloat(product.step)
  const min = parseFloat(product.min_qty)
  const cur = parseFloat(String(value))
  const dec = () => {
    const next = addQty(String(cur), -step)
    if (next < min) onRemove?.()
    else onChange(next)
  }
  return (
    <div className="inline-flex items-center rounded-xl border border-stone-300 bg-white" role="group">
      <button type="button" disabled={busy} onClick={dec} aria-label={t('common.decrease')}
        className="h-10 w-10 text-xl font-bold text-stone-700 active:bg-stone-100 rounded-l-xl">−</button>
      <span className="min-w-[4.5rem] text-center text-sm font-semibold tabular-nums">
        {trimQty(cur)} {t(`units.${product.unit}`)}
      </span>
      <button type="button" disabled={busy} onClick={() => onChange(addQty(String(cur), step))} aria-label={t('common.increase')}
        className="h-10 w-10 text-xl font-bold text-brand-700 active:bg-brand-50 rounded-r-xl">+</button>
    </div>
  )
}
