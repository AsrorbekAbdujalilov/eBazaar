import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useNavigate } from 'react-router-dom'
import { api, errorMessage } from '../../api/client'
import type { DeliveryInfo } from '../../api/types'
import { QtyStepper } from '../../components/QtyStepper'
import { Spinner } from '../../components/Spinner'
import { useToast } from '../../components/Toast'
import { useClearCart, useCart, useRemoveItem, useSetQuantity } from '../../features/cart/hooks'
import { formatPrice } from '../../lib/format'
import { useAuth } from '../../store/auth'

export default function CartPage() {
  const { t } = useTranslation()
  const nav = useNavigate()
  const toast = useToast()
  const qc = useQueryClient()
  const user = useAuth((s) => s.user)
  const { data: cart, isLoading } = useCart()
  const setQty = useSetQuantity()
  const remove = useRemoveItem()
  const clear = useClearCart()
  const [saving, setSaving] = useState(false)
  const [name, setName] = useState('')
  const info = useQuery({ queryKey: ['delivery-info'], queryFn: async () => (await api.get<DeliveryInfo>('/delivery/info/')).data })

  if (isLoading || !cart) return <Spinner />
  if (cart.items.length === 0)
    return (
      <div className="py-16 text-center">
        <div className="text-6xl">🛒</div>
        <p className="mt-3 text-stone-500">{t('cart.empty')}</p>
        <Link to="/" className="btn-primary mt-5">{t('cart.startShopping')}</Link>
      </div>
    )

  const min = info.data?.min_order_amount ?? 0
  const belowMin = cart.total < min
  const onErr = (e: unknown) => toast(errorMessage(e, t('common.error')), 'error')

  const saveTemplate = async () => {
    if (!name.trim()) return
    try {
      await api.post('/presets/from-cart/', { name: name.trim() })
      await qc.invalidateQueries({ queryKey: ['presets'] })
      toast(t('presets.saved'), 'success')
      setSaving(false)
      setName('')
    } catch (e) { onErr(e) }
  }

  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">{t('cart.title')}</h1>
        <button className="text-sm text-red-600" onClick={() => clear.mutate()}>{t('cart.clear')}</button>
      </div>
      <div className="card divide-y divide-stone-100">
        {cart.items.map((it) => (
          <div key={it.id} className="flex items-center gap-3 p-3">
            <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-xl bg-brand-50 text-3xl">{it.product.emoji || '🛒'}</div>
            <div className="min-w-0 flex-1">
              <div className="truncate font-semibold">{it.product.name}</div>
              <div className="text-sm text-stone-500">{formatPrice(it.product.price)} {t('common.currency')} / {t(`units.${it.product.unit}`)}</div>
              <div className="mt-1.5 flex items-center gap-3">
                <QtyStepper product={it.product} value={it.quantity}
                  onChange={(q) => setQty.mutate({ id: it.id, quantity: q }, { onError: onErr })}
                  onRemove={() => remove.mutate(it.id)} />
                <button className="text-sm text-stone-400 hover:text-red-600" onClick={() => remove.mutate(it.id)} aria-label={t('common.remove')}>🗑</button>
              </div>
            </div>
            <div className="text-right font-bold tabular-nums">{formatPrice(it.line_total)}</div>
          </div>
        ))}
      </div>

      <div className="card space-y-2 p-4">
        <div className="flex justify-between text-lg font-bold"><span>{t('cart.total')}</span><span>{formatPrice(cart.total)} {t('common.currency')}</span></div>
        <p className="text-xs text-stone-500">{t('cart.priceNote')}</p>
        {belowMin && <p className="rounded-lg bg-amber-50 p-2 text-sm text-amber-800">{t('cart.minOrder', { amount: formatPrice(min) })}</p>}
        <button className="btn-primary btn-lg w-full" disabled={belowMin}
          onClick={() => (user ? nav('/checkout') : nav('/login', { state: { from: '/checkout' } }))}>
          {user ? t('cart.checkout') : t('cart.loginToCheckout')}
        </button>
        {user && (saving ? (
          <div className="flex gap-2">
            <input className="input" placeholder={t('presets.namePlaceholder')} value={name} onChange={(e) => setName(e.target.value)} />
            <button className="btn-primary" onClick={saveTemplate}>{t('common.save')}</button>
          </div>
        ) : (
          <button className="btn-outline w-full" onClick={() => setSaving(true)}>⭐ {t('presets.saveFromCart')}</button>
        ))}
      </div>
    </div>
  )
}
