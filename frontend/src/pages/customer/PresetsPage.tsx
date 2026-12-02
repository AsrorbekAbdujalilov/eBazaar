import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router-dom'
import { api, errorMessage } from '../../api/client'
import type { Cart, Preset } from '../../api/types'
import { Spinner } from '../../components/Spinner'
import { useToast } from '../../components/Toast'
import { useAuth } from '../../store/auth'
import { useLanguage } from '../../store/language'
import { formatPrice, trimQty } from '../../lib/format'

export default function PresetsPage() {
  const { t } = useTranslation()
  const lang = useLanguage((s) => s.language)
  const userId = useAuth((s) => s.user?.id ?? 0)
  const toast = useToast()
  const nav = useNavigate()
  const qc = useQueryClient()
  const [open, setOpen] = useState<number | null>(null)
  const { data, isLoading } = useQuery({ queryKey: ['presets', lang], queryFn: async () => (await api.get<Preset[]>('/presets/')).data })

  const use = useMutation({
    mutationFn: async (id: number) => (await api.post<{ added: string[]; skipped: string[]; cart: Cart }>(`/presets/${id}/to-cart/`)).data,
    onSuccess: (r) => {
      qc.setQueryData(['cart', userId], r.cart)
      toast(t('presets.added', { n: r.added.length }), 'success')
      if (r.skipped.length) toast(t('presets.skipped', { items: r.skipped.join(', ') }), 'info')
      nav('/cart')
    },
    onError: (e) => toast(errorMessage(e, t('common.error')), 'error'),
  })
  const del = useMutation({
    mutationFn: async (id: number) => api.delete(`/presets/${id}/`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['presets'] }),
  })

  if (isLoading) return <Spinner />
  return (
    <div className="mx-auto max-w-2xl space-y-3">
      <h1 className="text-2xl font-bold">{t('presets.title')}</h1>
      <p className="text-sm text-stone-500">{t('presets.hint')}</p>
      {!data?.length && <div className="py-10 text-center text-stone-500"><div className="text-5xl">⭐</div><p className="mt-2">{t('presets.empty')}</p></div>}
      {data?.map((p) => (
        <div key={p.id} className="card p-4">
          <div className="flex items-center justify-between gap-2">
            <button className="min-w-0 text-left" onClick={() => setOpen(open === p.id ? null : p.id)}>
              <div className="truncate font-bold">⭐ {p.name}</div>
              <div className="text-sm text-stone-500">{t('orders.itemsCount', { n: p.items.length })} · {formatPrice(p.total)} {t('common.currency')}</div>
            </button>
            <div className="flex shrink-0 gap-2">
              <button className="btn-primary" disabled={use.isPending} onClick={() => use.mutate(p.id)}>{t('presets.use')}</button>
              <button className="btn-outline" aria-label={t('common.remove')} onClick={() => confirm(t('presets.deleteConfirm')) && del.mutate(p.id)}>🗑</button>
            </div>
          </div>
          {open === p.id && (
            <ul className="mt-3 divide-y divide-stone-100 text-sm">
              {p.items.map((i) => (
                <li key={i.id} className={`flex justify-between py-1.5 ${i.is_active ? '' : 'text-stone-400 line-through'}`}>
                  <span>{i.product.emoji} {i.product.name}{!i.is_active && ` (${t('presets.inactive')})`}</span>
                  <span>{trimQty(i.quantity)} {t(`units.${i.product.unit}`)}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      ))}
    </div>
  )
}
