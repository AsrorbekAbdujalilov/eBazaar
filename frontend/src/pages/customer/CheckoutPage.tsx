import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Navigate, useNavigate } from 'react-router-dom'
import { api, errorMessage } from '../../api/client'
import type { Address, DeliveryInfo, Order, PaymentMethod, Slot } from '../../api/types'
import { Spinner } from '../../components/Spinner'
import { useToast } from '../../components/Toast'
import { useCart } from '../../features/cart/hooks'
import { AddressForm } from '../../features/checkout/AddressForm'
import { fmtDate, fmtTime, formatPrice, tashkentDate } from '../../lib/format'
import { useLanguage } from '../../store/language'

export default function CheckoutPage() {
  const { t } = useTranslation()
  const lang = useLanguage((s) => s.language)
  const nav = useNavigate()
  const toast = useToast()
  const qc = useQueryClient()
  const { data: cart, isLoading } = useCart()
  const info = useQuery({ queryKey: ['delivery-info'], queryFn: async () => (await api.get<DeliveryInfo>('/delivery/info/')).data })
  const addresses = useQuery({ queryKey: ['addresses'], queryFn: async () => (await api.get<Address[]>('/addresses/')).data })

  const [addressId, setAddressId] = useState<number | null>(null)
  const [adding, setAdding] = useState(false)
  const [dayOffset, setDayOffset] = useState(0)
  const [slot, setSlot] = useState<string | null>(null)
  const [payment, setPayment] = useState<PaymentMethod>('cash')
  const [comment, setComment] = useState('')

  const date = tashkentDate(dayOffset)
  const slots = useQuery({ queryKey: ['slots', date], queryFn: async () => (await api.get<Slot[]>('/delivery/slots/', { params: { date } })).data })

  useEffect(() => {
    if (addressId === null && addresses.data?.length) setAddressId((addresses.data.find((a) => a.is_default) ?? addresses.data[0]).id)
  }, [addresses.data, addressId])
  useEffect(() => setSlot(null), [dayOffset])

  const place = useMutation({
    mutationFn: async () => (await api.post<Order>('/orders/', { address: addressId, slot_start: slot, payment_method: payment, comment })).data,
    onSuccess: async (order) => {
      await qc.invalidateQueries({ queryKey: ['cart'] })
      await qc.invalidateQueries({ queryKey: ['orders'] })
      toast(t('checkout.placed'), 'success')
      nav(`/orders/${order.id}`, { replace: true })
    },
    onError: (e) => { toast(errorMessage(e, t('common.error')), 'error'); void slots.refetch() },
  })

  if (isLoading || addresses.isLoading || !info.data) return <Spinner />
  if (!cart || cart.items.length === 0) return <Navigate to="/cart" replace />

  const fee = info.data.delivery_fee
  const days = Array.from({ length: info.data.days_ahead + 1 }, (_, i) => i)
  const canPlace = !!addressId && !!slot && cart.total >= info.data.min_order_amount && !place.isPending
  const noAddr = !addresses.data?.length

  return (
    <div className="mx-auto grid max-w-4xl gap-4 md:grid-cols-[1fr_20rem]">
      <div className="space-y-4">
        <h1 className="text-2xl font-bold md:col-span-2">{t('checkout.title')}</h1>

        <section className="card space-y-3 p-4">
          <h2 className="font-bold">1. {t('checkout.address')}</h2>
          {adding || noAddr ? (
            <AddressForm
              onCancel={noAddr ? undefined : () => setAdding(false)}
              onCreated={async (a) => { await qc.invalidateQueries({ queryKey: ['addresses'] }); setAddressId(a.id); setAdding(false) }}
            />
          ) : (
            <>
              {addresses.data!.map((a) => (
                <label key={a.id} className={`flex cursor-pointer items-start gap-3 rounded-xl border p-3 ${addressId === a.id ? 'border-brand-600 bg-brand-50' : 'border-stone-200'}`}>
                  <input type="radio" className="mt-1" checked={addressId === a.id} onChange={() => setAddressId(a.id)} />
                  <span><b>{a.title || t('address.default')}</b><br /><span className="text-sm text-stone-600">{a.full}</span></span>
                </label>
              ))}
              <button className="btn-outline" onClick={() => setAdding(true)}>＋ {t('address.add')}</button>
            </>
          )}
        </section>

        <section className="card space-y-3 p-4">
          <h2 className="font-bold">2. {t('checkout.time')}</h2>
          <p className="text-xs text-stone-500">{t('checkout.leadNote', { h: info.data.lead_time_hours })}</p>
          <div className="-mx-1 flex gap-2 overflow-x-auto px-1 pb-1">
            {days.map((d) => (
              <button key={d} onClick={() => setDayOffset(d)}
                className={`shrink-0 rounded-xl border px-4 py-2 text-sm font-medium ${dayOffset === d ? 'border-brand-600 bg-brand-600 text-white' : 'border-stone-300 bg-white'}`}>
                {d === 0 ? t('checkout.today') : d === 1 ? t('checkout.tomorrow') : fmtDate(new Date(Date.now() + d * 86400000).toISOString(), lang)}
              </button>
            ))}
          </div>
          {slots.isLoading ? <Spinner /> : (
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
              {slots.data?.map((s) => (
                <button key={s.start} disabled={!s.available} onClick={() => setSlot(s.start)}
                  className={`rounded-xl border px-3 py-3 text-sm font-semibold ${slot === s.start ? 'border-brand-600 bg-brand-600 text-white' : s.available ? 'border-stone-300 bg-white' : 'border-stone-200 bg-stone-100 text-stone-400 line-through'}`}>
                  {fmtTime(s.start)} – {fmtTime(s.end)}
                  {s.full && <span className="block text-xs font-normal no-underline">{t('checkout.full')}</span>}
                </button>
              ))}
            </div>
          )}
        </section>

        <section className="card space-y-3 p-4">
          <h2 className="font-bold">3. {t('checkout.payment')}</h2>
          {(['cash', 'card'] as PaymentMethod[]).map((m) => (
            <label key={m} className={`flex cursor-pointer items-center gap-3 rounded-xl border p-3 ${payment === m ? 'border-brand-600 bg-brand-50' : 'border-stone-200'}`}>
              <input type="radio" checked={payment === m} onChange={() => setPayment(m)} />
              {m === 'cash' ? '💵' : '💳'} {t(`checkout.pay_${m}`)}
            </label>
          ))}
          <div>
            <label className="label">{t('checkout.comment')}</label>
            <textarea className="input" rows={2} value={comment} onChange={(e) => setComment(e.target.value)} />
          </div>
        </section>
      </div>

      <aside className="h-fit space-y-3 md:sticky md:top-20">
        <div className="card space-y-2 p-4">
          <h2 className="font-bold">{t('checkout.summary')}</h2>
          <div className="flex justify-between text-sm"><span>{t('checkout.items', { n: cart.items.length })}</span><span>{formatPrice(cart.total)}</span></div>
          <div className="flex justify-between text-sm"><span>{t('checkout.delivery')}</span><span>{fee ? formatPrice(fee) : t('checkout.free')}</span></div>
          <div className="flex justify-between border-t border-stone-100 pt-2 text-lg font-bold"><span>{t('cart.total')}</span><span>{formatPrice(cart.total + fee)} {t('common.currency')}</span></div>
          <p className="text-xs text-stone-500">{t('cart.priceNote')}</p>
          <button className="btn-primary btn-lg w-full" disabled={!canPlace} onClick={() => place.mutate()}>{t('checkout.place')}</button>
          {!slot && <p className="text-center text-xs text-stone-400">{t('checkout.pickSlot')}</p>}
        </div>
      </aside>
    </div>
  )
}
