# Online Bazaar: project guide

## What this is
An online bazaar for one real bazaar (more later). Customers order products from a catalog. **We hold no stock.** After an order is placed:
1. A **collector** (worker) claims it, walks the bazaar and buys each item, ticking a checklist.
2. A **courier** (worker) claims the collected order and delivers it.
3. The **customer** watches the checklist and status update **in real time**.

## Fixed product decisions (don't change without asking the user)
| Topic | Decision |
|---|---|
| Languages | **Uzbek (default)**, Russian, English: UI, product data and API error messages |
| Backend | Django 5 + Django REST Framework, **API only** (no Django templates for the app; Django admin is fine) |
| Frontend | Vite + React + TypeScript, talks to the backend only through the REST API + WebSocket |
| Auth | Phone + SMS one-time code (Eskiz.uz). JWT (simplejwt). In dev the code is printed to the console |
| Roles | `customer`, `collector`, `courier`, `admin` (one `role` field on User) |
| Pricing | **Fixed catalog prices** in UZS (integers). The business absorbs bazaar price differences |
| Out of stock | The collector marks the item `unavailable` → it is removed from the total and the customer sees it live |
| Payment | Cash/card **on delivery** only. `payment_method` field exists so Click/Payme can be added later |
| Delivery time | **1-hour slots** within admin-set working hours. Earliest slot ≥ **now + 2 hours**. Each slot has a capacity |
| Units | Mixed: `kg`, `piece`, `bunch`, `liter`, `pack`, each with a `step` (e.g. 0.5 kg) and `min_qty` |
| Bazaars | One for now. Don't hard-code assumptions that make adding more impossible |
| Time zone | `Asia/Tashkent` everywhere |

## Core flows
- **Guest cart**: guests can browse and add to cart. The cart lives **on the backend**, identified by a UUID token in localStorage and sent as the `X-Cart-Token` header. On login/register the guest cart **merges** into the user's cart (quantities add up). Checkout needs login. After login, send the user back to where they were.
- **Checkout**: address + date/slot + payment method + comment → `POST /orders`. The server checks the slot (lead time, working hours, capacity), the minimum order amount and active products, copies a snapshot of each item (name, unit, price) into `OrderItem`, then empties the cart.
- **Templates ("presets")**: saved product + quantity combinations per user. Create one from the cart or from a past order. "Use template" **adds it to the cart** (it does not place an order directly), skipping inactive products with a notice.
- **Order states** (one service function does every change: checks role + current state, writes `OrderStatusLog`, sends the WebSocket event):
  `pending → collecting → ready_for_pickup → delivering → delivered`, plus `cancelled` (customer only while `pending`; admin any time).
- **Claiming**: collectors and couriers take orders from a queue. Use `select_for_update` in a transaction so two workers can never claim the same order.

## Repository layout
```
docker-compose.yml          # postgres + redis
backend/
  config/                   # settings, urls, asgi.py (Channels)
  apps/accounts/            # User(phone, role, language), OTPCode, Address, auth views
  apps/catalog/             # Category, Product (modeltranslation fields)
  apps/cart/                # Cart (user OR token), CartItem, merge service
  apps/delivery/            # DeliverySettings singleton, slot generator/validator
  apps/orders/              # Order, OrderItem, OrderStatusLog, services.py (state machine), customer + worker views
  apps/presets/             # Preset, PresetItem (the "templates" feature; named presets to avoid clashing with Django templates)
  apps/realtime/            # Channels consumers, broadcast helpers
  locale/                   # gettext .po files (uz, ru)
frontend/
  src/api/                  # axios client + types generated from OpenAPI
  src/i18n/locales/         # uz.json, ru.json, en.json
  src/features/<feature>/   # auth, catalog, cart, checkout, orders, presets: components + hooks + api calls
  src/pages/customer/       # customer screens
  src/pages/worker/         # collector + courier screens (/worker, role-gated)
  src/lib/ws.ts             # WebSocket hook (reconnect + polling fallback)
```

## Stack and libraries
- **Backend:** Django 5, DRF, djangorestframework-simplejwt, django-cors-headers, django-filter, django-modeltranslation, channels + channels-redis (served by daphne), drf-spectacular, PostgreSQL, Redis, pytest-django.
- **Frontend:** React + TS, Vite, React Router, TanStack Query (server state), Zustand (auth tokens, cart token, language), react-i18next, Tailwind CSS, axios, openapi-typescript.

## API conventions
- Base path `/api/v1/`. Schema at `/api/schema/`, Swagger UI at `/api/schema/swagger-ui/`.
- The axios client always sends `Authorization: Bearer <jwt>` (if logged in), `X-Cart-Token` (if present) and `Accept-Language: uz|ru|en`.
- Django `LocaleMiddleware` picks the language from `Accept-Language`. Translated model fields (`name`, `description`) are returned in that language. Error messages use `gettext`.
- Money: integer UZS. Quantities: `Decimal` (never float). Totals leave out `unavailable` items.
- Permissions: write a DRF permission class per role (`IsCustomer`, `IsCollector`, `IsCourier`); never check roles inline in views.
- Business logic goes in `services.py` per app. Views stay thin (validate → call service → serialize).
- WebSockets: `ws/orders/{id}/` (the customer who owns it + assigned workers) and `ws/worker/queue/` (collectors/couriers). JWT goes in the `?token=` query string. Event payloads are JSON: `{ "type": "...", "data": {...} }`.

## Main endpoints
- auth: `otp/request`, `otp/verify` (also merges the cart), `refresh`, `me`
- catalog: `categories`, `products?category=&search=&ordering=&page=`
- cart: `cart`, `cart/items`, `cart/items/{id}`
- `delivery/slots?date=`, `addresses`
- orders: `orders`, `orders/{id}`, `orders/{id}/cancel`
- presets: CRUD, `presets/from-cart`, `presets/from-order/{id}`, `presets/{id}/to-cart`
- worker: `worker/collect/queue`, `worker/collect/mine`, `worker/orders/{id}/claim-collect`, `worker/order-items/{id}`, `worker/orders/{id}/ready`, `worker/deliver/queue`, `worker/orders/{id}/claim-deliver`, `worker/orders/{id}/delivered`

## Frontend rules
- **Mobile-first**: most customers and all workers use phones. Worker screens need large tap targets.
- **No hard-coded UI text**: every string goes through `t('...')` and must exist in **all three** locale files (`uz` first).
- The language switcher is in the header. The choice is saved in localStorage and in `user.language` when logged in.
- The quantity stepper respects the product's `step` and `min_qty` and shows the unit (e.g. "1.5 kg").
- The order detail page uses the WebSocket for live updates. If the socket is down, fall back to polling.

## Commands (verified working)
```bash
docker compose up -d                                      # postgres + redis (optional, see note below)
cd backend && python -m venv .venv && .venv/Scripts/activate
pip install -r requirements.txt
python manage.py migrate && python manage.py seed_demo    # sample categories/products/workers
python -m daphne -b 127.0.0.1 -p 8000 config.asgi:application   # serves REST + WebSocket (runserver also works via daphne)
pytest
python scripts/build_translations.py                      # rebuilds locale/{uz,ru} .po/.mo (no GNU gettext on this Windows box)
# with gettext installed you can use instead: python manage.py makemessages -l uz -l ru && python manage.py compilemessages

cd frontend && npm install && npm run dev                 # http://localhost:5173, proxies /api and /ws to :8000
npm run gen:api                                           # regenerate TS types from /api/schema/ (backend must be running)
npm run check:i18n                                        # every t('key') exists in uz/ru/en and the 3 files match
npm run build && npm run lint
```
Dev environment: Windows. Use forward-slash paths in scripts; `.venv/Scripts/activate` (not `bin/`).

**Environment fallbacks:** without `POSTGRES_HOST` the backend uses SQLite, and without `REDIS_URL` Channels uses the in-memory layer, so everything runs with no Docker. Set `POSTGRES_HOST`/`REDIS_URL` for real deployments. The concurrent-claim race test is skipped on SQLite (`select_for_update` is a no-op there); run `pytest` with `POSTGRES_HOST` set to exercise it.

**Demo logins** (from `seed_demo`; the OTP is printed in the backend console): admin `+998900000000` (Django admin password `admin12345`), collector `+998900000001`, courier `+998900000002`, customer `+998900000003`.

## Build order
1. Backend setup, i18n, accounts + OTP + JWT, catalog + admin, seed command
2. Guest cart + merge; frontend skeleton (router, i18n, API client), catalog, cart, login
3. Delivery slots, addresses, checkout, customer orders
4. Worker API + state machine + Channels + worker panel + live order page
5. Presets (templates)
6. Polish, translation check across all 3 languages, tests

## Must-have tests
OTP flow + rate limit · guest-cart merge · slot validation (< 2h, outside hours, full slot) · state-machine permissions · two workers claiming the same order at once · totals excluding unavailable items · preset → cart skipping inactive products.

## Out of scope for now
Click/Payme online payment, Telegram/SMS status notifications, courier live GPS, multiple bazaars, price history. Don't build these unless asked, but don't block them either.
