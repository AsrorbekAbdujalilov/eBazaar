import { create } from 'zustand'
import { persist } from 'zustand/middleware'

function uuid() {
  if (crypto.randomUUID) return crypto.randomUUID()
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (c) => {
    const r = (Math.random() * 16) | 0
    return (c === 'x' ? r : (r & 0x3) | 0x8).toString(16)
  })
}

interface CartTokenState { token: string }

/** Guest cart identifier. Sent as X-Cart-Token; the backend merges it into the user's cart on login. */
export const useCartToken = create<CartTokenState>()(persist(() => ({ token: uuid() }), { name: 'bazaar-cart-token' }))
