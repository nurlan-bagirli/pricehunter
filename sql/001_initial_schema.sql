-- PriceHunter AZ initial schema
-- Run in Supabase SQL Editor. All monetary values use NUMERIC, never float.

create extension if not exists pgcrypto;

create table if not exists public.stores (
    id uuid primary key default gen_random_uuid(),
    name text not null,
    domain text not null unique,
    country_code char(2) not null default 'AZ',
    currency_code char(3) not null default 'AZN',
    adapter_key text,
    discovery_status text not null default 'candidate'
        check (discovery_status in ('candidate', 'verified', 'unsupported', 'paused')),
    access_notes text,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table if not exists public.products (
    id uuid primary key default gen_random_uuid(),
    canonical_name text not null,
    brand text,
    model text,
    gtin text,
    category text,
    attributes jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now()
);

create index if not exists products_gtin_idx on public.products (gtin) where gtin is not null;
create index if not exists products_brand_model_idx on public.products (lower(brand), lower(model));

create table if not exists public.product_offers (
    id uuid primary key default gen_random_uuid(),
    product_id uuid references public.products(id) on delete set null,
    store_id uuid not null references public.stores(id) on delete cascade,
    source_url text not null,
    source_product_id text,
    title text not null,
    current_price numeric(14,2),
    currency_code char(3) not null default 'AZN',
    availability text not null default 'unknown'
        check (availability in ('in_stock', 'out_of_stock', 'preorder', 'unknown')),
    image_url text,
    brand text,
    model text,
    gtin text,
    last_checked_at timestamptz,
    last_success_at timestamptz,
    extraction_status text not null default 'pending'
        check (extraction_status in ('pending', 'success', 'blocked', 'parse_error', 'network_error', 'unsupported')),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique (store_id, source_url)
);

create index if not exists offers_product_idx on public.product_offers (product_id);
create index if not exists offers_store_checked_idx on public.product_offers (store_id, last_checked_at desc);

create table if not exists public.price_history (
    id bigserial primary key,
    offer_id uuid not null references public.product_offers(id) on delete cascade,
    price numeric(14,2) not null check (price >= 0),
    currency_code char(3) not null,
    availability text not null default 'unknown',
    collected_at timestamptz not null default now()
);

create index if not exists price_history_offer_time_idx
    on public.price_history (offer_id, collected_at desc);

create table if not exists public.tracked_products (
    id uuid primary key default gen_random_uuid(),
    offer_id uuid not null references public.product_offers(id) on delete cascade,
    target_price numeric(14,2) check (target_price is null or target_price >= 0),
    notify_on_any_drop boolean not null default true,
    notify_on_back_in_stock boolean not null default true,
    is_active boolean not null default true,
    created_at timestamptz not null default now(),
    unique (offer_id)
);

create table if not exists public.notifications (
    id uuid primary key default gen_random_uuid(),
    tracked_product_id uuid references public.tracked_products(id) on delete set null,
    offer_id uuid references public.product_offers(id) on delete set null,
    channel text not null check (channel in ('telegram', 'web_push')),
    event_type text not null,
    old_price numeric(14,2),
    new_price numeric(14,2),
    currency_code char(3),
    payload jsonb not null default '{}'::jsonb,
    status text not null default 'pending'
        check (status in ('pending', 'sent', 'failed', 'skipped')),
    created_at timestamptz not null default now(),
    sent_at timestamptz
);

create table if not exists public.scrape_jobs (
    id uuid primary key default gen_random_uuid(),
    store_id uuid references public.stores(id) on delete set null,
    source_url text,
    job_type text not null default 'price_check',
    status text not null default 'queued'
        check (status in ('queued', 'running', 'success', 'failed', 'skipped')),
    error_code text,
    error_message text,
    started_at timestamptz,
    finished_at timestamptz,
    created_at timestamptz not null default now()
);

-- RLS is intentionally not enabled yet: authentication and ownership model
-- must be implemented before exposing database tables to browser clients.
-- Keep all service-role/database credentials on the backend only.
