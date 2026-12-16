# Contabo VPS deployment

The app is packaged as a single Docker service. The API/UI listens on port 8000 inside the container and is bound to 127.0.0.1 on the VPS so it is not exposed directly to the public internet.

## 1. Prepare the VPS

On Ubuntu 22.04/24.04:

```bash
sudo apt update
sudo apt install -y git docker.io docker-compose-v2
sudo systemctl enable --now docker
sudo usermod -aG docker "$USER"
```

Log out and back in after adding the user to the Docker group.

## 2. Clone and configure

```bash
sudo mkdir -p /opt/pricehunter
sudo chown "$USER":"$USER" /opt/pricehunter
git clone https://github.com/nurlan-bagirli/pricehunter.git /opt/pricehunter
cd /opt/pricehunter
cp .env.example .env
openssl rand -hex 32
nano .env
```

Set:
- `DATABASE_URL`: Supabase PostgreSQL **Session Pooler** connection string (IPv4-compatible), in SQLAlchemy format `postgresql+psycopg://...`.
- `APP_API_TOKEN`: output from `openssl rand -hex 32`.

Keep the database password and API token private. Never commit `.env`.

## 3. Start and verify

```bash
docker compose up -d --build
docker compose ps
curl http://127.0.0.1:8000/health
```

OpenAPI documentation is at `http://127.0.0.1:8000/docs` from the VPS or through an SSH tunnel. The dashboard is served at the root path.

## 4. HTTPS reverse proxy

Install Caddy on the VPS and create `/etc/caddy/Caddyfile`:

```caddy
pricehunter.example.com {
    reverse_proxy 127.0.0.1:8000
}
```

Replace the example hostname with a domain whose DNS A record points to the VPS. Then:

```bash
sudo systemctl reload caddy
```

Caddy provisions HTTPS automatically when the domain resolves to the server and ports 80/443 are reachable.

## Current MVP boundary

This release provides a protected dashboard, product/URL records, manual baseline prices, target-price fields, and database-backed offer listing/deletion. It does **not** yet automatically scrape arbitrary stores, schedule price refreshes, or send Telegram/Web Push alerts. A store-specific adapter must be verified and implemented before automatic collection is enabled. Failed/blocked fetches must never be represented as a zero price or an out-of-stock result.
