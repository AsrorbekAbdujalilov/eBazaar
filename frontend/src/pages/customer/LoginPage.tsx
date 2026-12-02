import { useQueryClient } from '@tanstack/react-query'
import { useEffect, useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'
import { api, errorMessage } from '../../api/client'
import type { User } from '../../api/types'
import { useToast } from '../../components/Toast'
import { useAuth } from '../../store/auth'
import { useLanguage } from '../../store/language'

export default function LoginPage() {
  const { t } = useTranslation()
  const nav = useNavigate()
  const loc = useLocation()
  const toast = useToast()
  const qc = useQueryClient()
  const { user, setSession } = useAuth()
  const language = useLanguage((s) => s.language)
  const from = (loc.state as { from?: string } | null)?.from ?? '/'
  const [phone, setPhone] = useState('+998')
  const [code, setCode] = useState('')
  const [step, setStep] = useState<'phone' | 'code'>('phone')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [cooldown, setCooldown] = useState(0)

  useEffect(() => {
    if (cooldown <= 0) return
    const id = setTimeout(() => setCooldown((c) => c - 1), 1000)
    return () => clearTimeout(id)
  }, [cooldown])

  if (user) return <Navigate to={from} replace />

  const requestCode = async (e?: FormEvent) => {
    e?.preventDefault()
    setBusy(true); setError('')
    try {
      const { data } = await api.post('/auth/otp/request/', { phone })
      setPhone(data.phone)
      setStep('code')
      setCooldown(60)
    } catch (err) { setError(errorMessage(err, t('common.error'))) } finally { setBusy(false) }
  }

  const verify = async (e: FormEvent) => {
    e.preventDefault()
    setBusy(true); setError('')
    try {
      const { data } = await api.post<{ access: string; refresh: string; user: User }>('/auth/otp/verify/', { phone, code })
      setSession(data)
      // adopt the language chosen before login for this account
      if (data.user.language !== language) api.patch('/auth/me/', { language }).catch(() => {})
      await qc.invalidateQueries({ queryKey: ['cart'] })
      toast(t('auth.welcome'), 'success')
      nav(from, { replace: true })
    } catch (err) { setError(errorMessage(err, t('common.error'))) } finally { setBusy(false) }
  }

  return (
    <div className="mx-auto max-w-sm py-8">
      <div className="card space-y-4 p-6">
        <div className="text-center">
          <div className="text-5xl">🧺</div>
          <h1 className="mt-2 text-2xl font-bold">{t('auth.title')}</h1>
          <p className="mt-1 text-sm text-stone-500">{step === 'phone' ? t('auth.phoneHint') : t('auth.codeHint', { phone })}</p>
        </div>
        {step === 'phone' ? (
          <form onSubmit={requestCode} className="space-y-3">
            <div>
              <label className="label" htmlFor="phone">{t('auth.phone')}</label>
              <input id="phone" className="input" type="tel" inputMode="tel" autoComplete="tel" value={phone} onChange={(e) => setPhone(e.target.value)} />
            </div>
            {error && <p className="text-sm text-red-600">{error}</p>}
            <button className="btn-primary btn-lg w-full" disabled={busy}>{t('auth.getCode')}</button>
          </form>
        ) : (
          <form onSubmit={verify} className="space-y-3">
            <div>
              <label className="label" htmlFor="code">{t('auth.code')}</label>
              <input id="code" className="input text-center text-2xl tracking-[0.5em]" inputMode="numeric" autoComplete="one-time-code"
                maxLength={6} autoFocus value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))} />
            </div>
            {error && <p className="text-sm text-red-600">{error}</p>}
            <button className="btn-primary btn-lg w-full" disabled={busy || code.length < 6}>{t('auth.verify')}</button>
            <div className="flex justify-between text-sm">
              <button type="button" className="text-stone-500" onClick={() => { setStep('phone'); setCode(''); setError('') }}>{t('auth.changePhone')}</button>
              <button type="button" className="text-brand-700 disabled:text-stone-400" disabled={cooldown > 0 || busy} onClick={() => requestCode()}>
                {cooldown > 0 ? t('auth.resendIn', { s: cooldown }) : t('auth.resend')}
              </button>
            </div>
          </form>
        )}
        <p className="text-center text-xs text-stone-400">{t('auth.autoRegister')}</p>
      </div>
    </div>
  )
}
