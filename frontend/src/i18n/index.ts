import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'
import en from './locales/en.json'
import ru from './locales/ru.json'
import uz from './locales/uz.json'
import { useLanguage } from '../store/language'

i18n.use(initReactI18next).init({
  resources: { uz: { translation: uz }, ru: { translation: ru }, en: { translation: en } },
  lng: useLanguage.getState().language,
  fallbackLng: 'uz',
  interpolation: { escapeValue: false },
})

useLanguage.subscribe((s) => {
  void i18n.changeLanguage(s.language)
  document.documentElement.lang = s.language
})
document.documentElement.lang = useLanguage.getState().language

export default i18n
