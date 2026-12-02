import { useInfiniteQuery, useQuery } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api/client'
import type { Category, Paginated, Product } from '../../api/types'
import { Spinner } from '../../components/Spinner'
import { ProductCard } from '../../features/catalog/ProductCard'
import { useLanguage } from '../../store/language'

export default function HomePage() {
  const { t } = useTranslation()
  const lang = useLanguage((s) => s.language)
  const [category, setCategory] = useState<number | null>(null)
  const [search, setSearch] = useState('')
  const [debounced, setDebounced] = useState('')
  const [ordering, setOrdering] = useState('name')

  useEffect(() => {
    const id = setTimeout(() => setDebounced(search.trim()), 300)
    return () => clearTimeout(id)
  }, [search])

  const cats = useQuery({
    queryKey: ['categories', lang],
    queryFn: async () => (await api.get<Category[]>('/categories/')).data,
  })
  const products = useInfiniteQuery({
    queryKey: ['products', lang, category, debounced, ordering],
    initialPageParam: 1,
    queryFn: async ({ pageParam }) =>
      (await api.get<Paginated<Product>>('/products/', {
        params: { page: pageParam, category: category ?? undefined, search: debounced || undefined, ordering },
      })).data,
    getNextPageParam: (last, pages) => (last.next ? pages.length + 1 : undefined),
  })
  const items = products.data?.pages.flatMap((p) => p.results) ?? []

  const chip = (active: boolean) =>
    `shrink-0 rounded-full border px-4 py-2 text-sm font-medium ${active ? 'border-brand-600 bg-brand-600 text-white' : 'border-stone-300 bg-white text-stone-700'}`

  return (
    <div className="space-y-4">
      <section className="rounded-2xl bg-gradient-to-br from-brand-600 to-brand-900 p-5 text-white">
        <h1 className="text-2xl font-extrabold">{t('home.title')}</h1>
        <p className="mt-1 text-brand-100">{t('home.subtitle')}</p>
      </section>

      <div className="flex gap-2">
        <input className="input" type="search" placeholder={t('catalog.search')} value={search} onChange={(e) => setSearch(e.target.value)} />
        <select className="input !w-auto" value={ordering} onChange={(e) => setOrdering(e.target.value)} aria-label={t('catalog.sort')}>
          <option value="name">{t('catalog.sortName')}</option>
          <option value="price">{t('catalog.sortPriceAsc')}</option>
          <option value="-price">{t('catalog.sortPriceDesc')}</option>
        </select>
      </div>

      <div className="-mx-4 flex gap-2 overflow-x-auto px-4 pb-1">
        <button className={chip(category === null)} onClick={() => setCategory(null)}>{t('catalog.all')}</button>
        {cats.data?.map((c) => (
          <button key={c.id} className={chip(category === c.id)} onClick={() => setCategory(c.id)}>{c.icon} {c.name}</button>
        ))}
      </div>

      {products.isLoading ? <Spinner /> : items.length === 0 ? (
        <p className="py-10 text-center text-stone-500">{t('catalog.empty')}</p>
      ) : (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
          {items.map((p) => <ProductCard key={p.id} product={p} />)}
        </div>
      )}
      {products.hasNextPage && (
        <button className="btn-outline mx-auto flex" disabled={products.isFetchingNextPage} onClick={() => products.fetchNextPage()}>
          {t('catalog.loadMore')}
        </button>
      )}
    </div>
  )
}
