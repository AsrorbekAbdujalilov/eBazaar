import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../api/client'
import type { Cart } from '../../api/types'
import { useAuth } from '../../store/auth'

export function useCart() {
  const userId = useAuth((s) => s.user?.id ?? 0)
  return useQuery({ queryKey: ['cart', userId], queryFn: async () => (await api.get<Cart>('/cart/')).data })
}

function useCartMutation<V>(fn: (v: V) => Promise<Cart>) {
  const qc = useQueryClient()
  const userId = useAuth((s) => s.user?.id ?? 0)
  return useMutation({
    mutationFn: fn,
    onSuccess: (cart) => qc.setQueryData(['cart', userId], cart),
  })
}

export const useAddToCart = () =>
  useCartMutation(async (v: { product: number; quantity: number }) => (await api.post<Cart>('/cart/items/', v)).data)

export const useSetQuantity = () =>
  useCartMutation(async (v: { id: number; quantity: number }) =>
    (await api.patch<Cart>(`/cart/items/${v.id}/`, { quantity: v.quantity })).data)

export const useRemoveItem = () =>
  useCartMutation(async (id: number) => (await api.delete<Cart>(`/cart/items/${id}/`)).data)

export const useClearCart = () => useCartMutation<void>(async () => (await api.delete<Cart>('/cart/')).data)
