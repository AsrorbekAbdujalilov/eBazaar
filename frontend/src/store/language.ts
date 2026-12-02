import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { Lang } from '../api/types'

export const LANGS: { code: Lang; label: string }[] = [
  { code: 'uz', label: 'Oʻzbekcha' },
  { code: 'ru', label: 'Русский' },
  { code: 'en', label: 'English' },
]

interface LangState { language: Lang; setLanguage: (l: Lang) => void }

export const useLanguage = create<LangState>()(
  persist((set) => ({ language: 'uz', setLanguage: (language) => set({ language }) }), { name: 'bazaar-lang' }),
)
