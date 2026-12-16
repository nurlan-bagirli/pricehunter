# PriceHunter

PriceHunter is a personal price-tracking application, starting in Azerbaijan (AZN) with a country-aware architecture for future expansion.

## Current implementation

The repository now contains an early usable MVP foundation:

- Responsive Azerbaijani dashboard served by FastAPI.
- API-token protected database endpoints.
- Product URL records and manually entered baseline prices.
- Optional target-price tracking.
- Price-history insertion for manually entered prices.
- Product listing, summary counts, and deletion.
- Supabase PostgreSQL integration using the isolated `pricehunter` schema.
- Docker deployment starter and Contabo deployment guide.

**Important:** automatic price extraction from arbitrary stores, scheduled refreshes, and Telegram/Web Push alerts are not yet enabled. Store-specific adapters must be implemented and verified before automated collection is activated.

## Stack

- FastAPI + Python 3.12
- Supabase PostgreSQL
- SQLAlchemy + psycopg
- Docker Compose
- Responsive HTML/CSS/JavaScript dashboard

## Run locally

1. Copy `.env.example` to `.env`.
2. Configure `DATABASE_URL` and a strong `APP_API_TOKEN`.
3. Start:

```bash
docker compose up -d --build
```

4. Open `http://localhost:8000`.
5. Enter the API token using the **API açarı** control.

Health endpoint: `/health`  
OpenAPI: `/docs`

## VPS deployment

See [Contabo VPS deployment](docs/deployment-contabo.md) for Docker, Supabase Session Pooler, and HTTPS reverse-proxy instructions.

## API

All `/api/v1` endpoints require:

```http
Authorization: Bearer YOUR_APP_API_TOKEN
```

- `GET /api/v1/summary`
- `GET /api/v1/offers`
- `POST /api/v1/offers`
- `PUT /api/v1/offers/{offer_id}/target`
- `DELETE /api/v1/offers/{offer_id}`

## Reliability and collection policy

1. Prefer official APIs, public feeds, sitemaps, and structured product metadata (JSON-LD).
2. Respect store terms, robots guidance, rate limits, and access controls.
3. Do not bypass CAPTCHAs, login walls, or anti-bot protections.
4. Match products using GTIN/EAN, brand, model, and variant attributes—not title similarity alone.
5. A failed or blocked fetch must never become a zero price or an out-of-stock result.
6. Do not expose database credentials or API tokens in frontend code or Git.

## Roadmap

- [x] Repository foundation and isolated database schema
- [x] Responsive dashboard and protected API
- [x] Manual baseline price records and target-price fields
- [ ] Product identity normalization and matching
- [ ] First verified Azerbaijan store adapters
- [ ] Safe scheduled price refresh worker
- [ ] Price history charts and target-price notifications
- [ ] Telegram notifications
- [ ] Web Push / PWA installability
- [ ] International store and currency support
