import type { Lang } from '../api/types'

export const formatPrice = (n: number) => new Intl.NumberFormat('ru-RU').format(n).replace(/ /g, ' ')

export const trimQty = (q: string | number) => String(parseFloat(String(q)))

export function decimalsFor(step: string) {
  const s = parseFloat(step)
  return s >= 1 ? 0 : String(s).split('.')[1]?.length ?? 0
}

/** Add `delta` to a decimal quantity without float drift (qty values have max 3 decimals). */
export function addQty(q: string, delta: number) {
  return Math.round((parseFloat(q) + delta) * 1000) / 1000
}

export const localeFor = (l: Lang) => (l === 'uz' ? 'uz-UZ' : l === 'ru' ? 'ru-RU' : 'en-GB')

export function fmtTime(iso: string) {
  const d = new Date(iso)
  return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', timeZone: 'Asia/Tashkent' })
}

export function fmtDate(iso: string, lang: Lang) {
  return new Date(iso).toLocaleDateString(localeFor(lang), { day: 'numeric', month: 'long', timeZone: 'Asia/Tashkent' })
}

/** YYYY-MM-DD for a day offset in Asia/Tashkent. */
export function tashkentDate(offsetDays = 0) {
  const d = new Date(Date.now() + offsetDays * 86400000)
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Tashkent' }).format(d)
}
