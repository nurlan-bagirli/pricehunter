from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from app.core.config import get_settings
from app.services.url_validation import validate_product_url

settings = get_settings()
app = FastAPI(
    title=settings.app_name,
    version="0.2.0",
    description="Personal price monitoring API for Azerbaijan.",
)
STATIC_DIR = Path(__file__).parent / "static"
_engine: Engine | None = None


def get_engine() -> Engine:
    global _engine
    if not settings.database_url:
        raise HTTPException(status_code=503, detail="DATABASE_URL is not configured.")
    if _engine is None:
        _engine = create_engine(
            settings.database_url,
            pool_pre_ping=True,
            pool_size=3,
            max_overflow=2,
            connect_args={"options": "-csearch_path=pricehunter"},
        )
    return _engine


def require_api_token(authorization: str | None = Header(default=None)) -> None:
    if not settings.app_api_token:
        raise HTTPException(status_code=503, detail="APP_API_TOKEN is not configured.")
    if authorization != f"Bearer {settings.app_api_token}":
        raise HTTPException(status_code=401, detail="Invalid API token.")


class OfferCreate(BaseModel):
    url: str = Field(min_length=10, max_length=2048)
    title: str = Field(min_length=2, max_length=300)
    price: Decimal | None = Field(default=None, ge=0)
    currency_code: str = Field(default="AZN", min_length=3, max_length=3)
    brand: str | None = Field(default=None, max_length=120)
    model: str | None = Field(default=None, max_length=120)
    gtin: str | None = Field(default=None, max_length=32)
    target_price: Decimal | None = Field(default=None, ge=0)


class TargetUpdate(BaseModel):
    target_price: Decimal | None = Field(default=None, ge=0)


@app.get("/health", tags=["system"])
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "pricehunter-api", "environment": settings.app_env}


@app.get("/", include_in_schema=False)
async def dashboard():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/v1/summary", dependencies=[Depends(require_api_token)])
def summary():
    engine = get_engine()
    with engine.begin() as conn:
        offers = conn.execute(text("""
            select count(*) as total,
                   count(*) filter (where extraction_status = 'success') as active,
                   count(*) filter (where extraction_status not in ('success')) as pending
            from product_offers
        """)).mappings().one()
        tracked = conn.execute(text("select count(*) from tracked_products where is_active")).scalar_one()
        stores = conn.execute(text("select count(*) from stores")).scalar_one()
    return {"offers": offers["total"], "active": offers["active"], "pending": offers["pending"],
            "tracked": tracked, "stores": stores}


@app.get("/api/v1/offers", dependencies=[Depends(require_api_token)])
def list_offers():
    engine = get_engine()
    with engine.begin() as conn:
        rows = conn.execute(text("""
            select o.id, o.title, o.source_url, o.current_price, o.currency_code,
                   o.availability, o.extraction_status, o.last_checked_at,
                   s.name as store_name, t.target_price, t.is_active as is_tracked
            from product_offers o
            join stores s on s.id = o.store_id
            left join tracked_products t on t.offer_id = o.id
            order by o.created_at desc limit 250
        """)).mappings().all()
    return [dict(row) for row in rows]


@app.post("/api/v1/offers", dependencies=[Depends(require_api_token)], status_code=201)
def create_offer(payload: OfferCreate):
    try:
        safe_url = validate_product_url(payload.url)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    parsed = urlsplit(safe_url)
    domain = (parsed.hostname or "").lower()
    engine = get_engine()
    now = datetime.now(timezone.utc)
    with engine.begin() as conn:
        store = conn.execute(text("""
            insert into stores (name, domain, country_code, currency_code, discovery_status)
            values (:name, :domain, 'AZ', :currency, 'candidate')
            on conflict (domain) do update set updated_at = now()
            returning id
        """), {"name": domain, "domain": domain, "currency": payload.currency_code.upper()}).mappings().one()
        offer = conn.execute(text("""
            insert into product_offers
              (store_id, source_url, title, current_price, currency_code, brand, model, gtin,
               last_checked_at, extraction_status)
            values
              (:store_id, :url, :title, :price, :currency, :brand, :model, :gtin, :checked, :status)
            on conflict (store_id, source_url) do update set
              title = excluded.title,
              brand = coalesce(excluded.brand, product_offers.brand),
              model = coalesce(excluded.model, product_offers.model),
              gtin = coalesce(excluded.gtin, product_offers.gtin),
              updated_at = now()
            returning id, title, current_price, currency_code, extraction_status
        """), {
            "store_id": store["id"], "url": safe_url, "title": payload.title,
            "price": payload.price, "currency": payload.currency_code.upper(),
            "brand": payload.brand, "model": payload.model, "gtin": payload.gtin,
            "checked": now if payload.price is not None else None,
            "status": "success" if payload.price is not None else "pending",
        }).mappings().one()
        if payload.price is not None:
            conn.execute(text("""
                insert into price_history (offer_id, price, currency_code, collected_at)
                values (:id, :price, :currency, :collected)
            """), {"id": offer["id"], "price": payload.price,
                   "currency": payload.currency_code.upper(), "collected": now})
        if payload.target_price is not None:
            conn.execute(text("""
                insert into tracked_products (offer_id, target_price)
                values (:id, :target)
                on conflict (offer_id) do update set target_price = excluded.target_price,
                  is_active = true
            """), {"id": offer["id"], "target": payload.target_price})
    return {"id": str(offer["id"]), "title": offer["title"],
            "status": offer["extraction_status"], "note":
            "Manual baseline saved. Automatic store extraction is not enabled for this domain yet."}


@app.put("/api/v1/offers/{offer_id}/target", dependencies=[Depends(require_api_token)])
def update_target(offer_id: UUID, payload: TargetUpdate):
    engine = get_engine()
    with engine.begin() as conn:
        exists = conn.execute(text("select id from product_offers where id=:id"),
                              {"id": offer_id}).first()
        if not exists:
            raise HTTPException(status_code=404, detail="Offer not found.")
        conn.execute(text("""
            insert into tracked_products (offer_id, target_price)
            values (:id, :target)
            on conflict (offer_id) do update set target_price=excluded.target_price,
              is_active=true
        """), {"id": offer_id, "target": payload.target_price})
    return {"ok": True, "offer_id": str(offer_id), "target_price": payload.target_price}


@app.delete("/api/v1/offers/{offer_id}", dependencies=[Depends(require_api_token)])
def delete_offer(offer_id: UUID):
    engine = get_engine()
    with engine.begin() as conn:
        result = conn.execute(text("delete from product_offers where id=:id"), {"id": offer_id})
        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="Offer not found.")
    return {"ok": True}
