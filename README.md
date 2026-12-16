# PriceHunter AZ

Personal price-monitoring platform for discovering Azerbaijani online stores, tracking product offers, recording price history, and sending Telegram/Web Push alerts. The architecture is country-aware so international markets can be added later without rewriting the core.

## Project status

**Phase 1 — foundation.** This repository contains the initial FastAPI service, configuration, database schema, adapter contract, and deployment starter. Store coverage and reliable extraction are added incrementally; the system does not claim that every website is automatically scrapeable.

## Architecture

- **API:** FastAPI
- **Database:** Supabase PostgreSQL
- **Collection:** pluggable store adapters (HTTP/HTML first; browser automation only when necessary and permitted)
- **Scheduling:** APScheduler in the worker process
- **Alerts:** Telegram first, Web Push integration next
- **Deployment:** Docker on an Ubuntu VPS

## Repository layout

```
app/
  api/routes/       # HTTP endpoints
  core/             # settings and shared utilities
  adapters/         # store-specific extraction modules
  services/         # discovery, matching, pricing, alerts
  workers/          # scheduled collection jobs
  main.py
sql/
  001_initial_schema.sql
.env.example
Dockerfile
pyproject.toml
```

## Quick start

1. Copy `.env.example` to `.env` and set values.
2. Create a Supabase project and run `sql/001_initial_schema.sql`.
3. Install dependencies: `pip install -e .`
4. Start the API: `uvicorn app.main:app --reload`
5. Open `/docs` for the API documentation.

Do not commit `.env`, API keys, Telegram tokens, cookies, or authenticated browser profiles.

## Collection policy and reliability

1. Prefer official APIs, public product feeds, and structured product metadata (JSON-LD).
2. Respect each site's terms, robots guidance, rate limits, and access controls.
3. Do not bypass CAPTCHAs, login walls, anti-bot controls, or technical restrictions.
4. Record the source URL, currency, collection time, availability, and extraction status.
5. Never compare products solely by a similar title: use brand, model, GTIN/EAN where available, and variant attributes.
6. Treat a failed fetch as an error, not as an out-of-stock or zero-price result.

## Initial roadmap

- [x] Repository foundation and modular architecture
- [x] Initial database schema
- [ ] Store discovery pipeline for Azerbaijani domains
- [ ] First verified store adapters
- [ ] Product search and URL tracking endpoints
- [ ] Price history and target-price rules
- [ ] Telegram notifications
- [ ] PWA and Web Push
- [ ] International country/currency support

## License

Private/personal project unless the repository owner chooses to publish a license.
