import { useTranslation } from 'react-i18next'
import type { Product } from '../../api/types'
import { errorMessage } from '../../api/client'
import { QtyStepper } from '../../components/QtyStepper'
import { useToast } from '../../components/Toast'
import { formatPrice, trimQty } from '../../lib/format'
import { useAddToCart, useCart, useRemoveItem, useSetQuantity } from '../cart/hooks'

export function ProductCard({ product }: { product: Product }) {
  const { t } = useTranslation()
  const toast = useToast()
  const { data: cart } = useCart()
  const add = useAddToCart()
  const setQty = useSetQuantity()
  const remove = useRemoveItem()
  const inCart = cart?.items.find((i) => i.product.id === product.id)
  const busy = add.isPending || setQty.isPending || remove.isPending
  const onErr = (e: unknown) => toast(errorMessage(e, t('common.error')), 'error')

  return (
    <div className="card flex flex-col overflow-hidden">
      <div className="flex h-28 items-center justify-center bg-brand-50 text-6xl">
        {product.image_url ? <img src={product.image_url} alt="" className="h-full w-full object-cover" /> : product.emoji || '🛒'}
      </div>
      <div className="flex flex-1 flex-col gap-1 p-3">
        <h3 className="font-semibold leading-tight">{product.name}</h3>
        <p className="text-sm text-stone-500">
          {formatPrice(product.price)} {t('common.currency')} / {t(`units.${product.unit}`)}
        </p>
        <p className="text-xs text-stone-400">
          {t('catalog.min')} {trimQty(product.min_qty)} {t(`units.${product.unit}`)}
        </p>
        <div className="mt-auto pt-2">
          {inCart ? (
            <QtyStepper
              product={product}
              value={inCart.quantity}
              busy={busy}
              onChange={(q) => setQty.mutate({ id: inCart.id, quantity: q }, { onError: onErr })}
              onRemove={() => remove.mutate(inCart.id, { onError: onErr })}
            />
          ) : (
            <button className="btn-primary w-full" disabled={busy}
              onClick={() => add.mutate({ product: product.id, quantity: parseFloat(product.min_qty) }, { onError: onErr })}>
              {t('catalog.add')}
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
