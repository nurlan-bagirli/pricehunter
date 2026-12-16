# Architecture decisions

## 1. Coverage model

"Search all Azerbaijani websites" is the product ambition, not a claim that every site can be crawled. The system maintains a continuously growing **store registry** with explicit states:

- `candidate`: domain discovered; not yet assessed.
- `verified`: extraction tested and repeatable.
- `unsupported`: blocked, inaccessible, or no reliable product data.
- `paused`: temporarily disabled.

Discovery sources are independent modules: user-submitted product URLs, known Azerbaijani retail domains, public search/provider APIs, public sitemaps, and product feeds. Search discovery proposes candidate domains; it does not automatically grant permission to crawl them.

## 2. Adapter strategy

Each store adapter implements the shared `StoreAdapter` contract. Prefer this extraction order:

1. Official API or public product feed.
2. JSON-LD Product / Offer structured data.
3. OpenGraph and visible HTML as a fallback.
4. Browser automation only for JavaScript-rendered pages where access is permitted and a normal HTTP request is insufficient.

Adapters must return normalized offer data with currency, source URL, collection timestamp, and availability. Unknown or ambiguous values remain unknown.

## 3. Product identity

A product match must consider GTIN/EAN, brand, model, variant attributes, and title. Similar titles alone are not enough. Color, storage, size, capacity, bundle, and generation differences can materially change the product.

## 4. Global expansion

Country-specific configuration belongs in data, not hard-coded scraper logic:

- ISO country code
- ISO currency code
- locale and language
- allowed discovery sources
- store domains
- tax/shipping display policy

The initial default is AZ / AZN. Future markets can be added through configuration and adapters.

## 5. Operational safeguards

- Apply per-domain rate limits and cache responses.
- Respect terms, robots guidance, and access controls.
- Do not bypass authentication, CAPTCHAs, or anti-bot measures.
- Validate URLs and block private, loopback, link-local, and reserved IP ranges before fetching (DNS rebinding protections required).
- Store extraction errors separately from product availability.
- Never store credentials, session cookies, or service-role keys in the repository.
- Keep Supabase service credentials server-side; enable RLS and ownership policies before exposing user data to browser clients.

## 6. First delivery sequence

1. API and configuration foundation.
2. Structured-data parser with fixtures and tests.
3. Domain registry and discovery candidate workflow.
4. Verified store adapters.
5. Offer persistence and price history.
6. Telegram, then Web Push.
7. PWA dashboard.
