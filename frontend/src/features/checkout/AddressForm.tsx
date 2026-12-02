import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { api, errorMessage } from '../../api/client'
import type { Address } from '../../api/types'

export function AddressForm({ onCreated, onCancel }: { onCreated: (a: Address) => void; onCancel?: () => void }) {
  const { t } = useTranslation()
  const [f, setF] = useState({ title: '', city: 'Toshkent', street: '', house: '', apartment: '', entrance: '', floor: '', landmark: '' })
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value })

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setBusy(true); setErr('')
    try {
      onCreated((await api.post<Address>('/addresses/', f)).data)
    } catch (x) { setErr(errorMessage(x, t('common.error'))) } finally { setBusy(false) }
  }
  const field = (k: keyof typeof f, label: string, required = false) => (
    <div>
      <label className="label">{label}</label>
      <input className="input" required={required} value={f[k]} onChange={set(k)} />
    </div>
  )
  return (
    <form onSubmit={submit} className="space-y-3">
      <div className="grid grid-cols-2 gap-3">
        {field('title', t('address.title'))}
        {field('city', t('address.city'), true)}
      </div>
      {field('street', t('address.street'), true)}
      <div className="grid grid-cols-2 gap-3">
        {field('house', t('address.house'))}
        {field('apartment', t('address.apartment'))}
        {field('entrance', t('address.entrance'))}
        {field('floor', t('address.floor'))}
      </div>
      {field('landmark', t('address.landmark'))}
      {err && <p className="text-sm text-red-600">{err}</p>}
      <div className="flex gap-2">
        <button className="btn-primary" disabled={busy}>{t('common.save')}</button>
        {onCancel && <button type="button" className="btn-outline" onClick={onCancel}>{t('common.cancel')}</button>}
      </div>
    </form>
  )
}
