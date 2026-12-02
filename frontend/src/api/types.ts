// Hand-written API types. `npm run gen:api` additionally generates src/api/schema.d.ts from /api/schema/.
export type Lang = 'uz' | 'ru' | 'en'
export type Role = 'customer' | 'collector' | 'courier' | 'admin'
export type Unit = 'kg' | 'piece' | 'bunch' | 'liter' | 'pack'

export interface User { id: number; phone: string; name: string; role: Role; language: Lang }
export interface Category { id: number; name: string; icon: string }
export interface Product {
  id: number; category: number; category_name: string; name: string; description: string
  image_url: string; emoji: string; price: number; unit: Unit; step: string; min_qty: string
}
export interface Paginated<T> { count: number; next: string | null; previous: string | null; results: T[] }
export interface CartItem { id: number; product: Product; quantity: string; line_total: number }
export interface Cart { id: number; items: CartItem[]; total: number }
export interface Address {
  id: number; title: string; city: string; street: string; house: string; apartment: string
  entrance: string; floor: string; landmark: string; is_default: boolean; full: string
}
export interface Slot { start: string; end: string; available: boolean; full: boolean; too_soon: boolean }
export interface DeliveryInfo {
  open_hour: number; close_hour: number; lead_time_hours: number; days_ahead: number
  min_order_amount: number; delivery_fee: number
}
export type OrderStatus = 'pending' | 'collecting' | 'ready_for_pickup' | 'delivering' | 'delivered' | 'cancelled'
export type ItemStatus = 'todo' | 'collected' | 'unavailable'
export type PaymentMethod = 'cash' | 'card'
export interface OrderItem {
  id: number; product: number | null; name: string; emoji: string; unit: Unit
  unit_price: number; quantity: string; status: ItemStatus; line_total: number
}
export interface Order {
  id: number; status: OrderStatus; address_text: string; contact_phone: string; comment: string
  delivery_slot_start: string; delivery_slot_end: string; payment_method: PaymentMethod
  delivery_fee: number; items_total: number; total: number; items: OrderItem[]
  logs: { from_status: string; to_status: OrderStatus; created_at: string }[]
  created_at: string; collector_name: string; courier_name: string; courier_phone: string
  customer_name?: string; customer_phone?: string
}
export interface OrderListItem {
  id: number; status: OrderStatus; delivery_slot_start: string; delivery_slot_end: string
  total: number; items_count: number; created_at: string
}
export interface PresetItem { id: number; product: Product; quantity: string; is_active: boolean }
export interface Preset { id: number; name: string; items: PresetItem[]; total: number; created_at: string }
export interface WsEvent { type: string; data: { id?: number; status?: OrderStatus; total?: number; item_id?: number; items?: { id: number; status: ItemStatus; line_total: number }[] } }
