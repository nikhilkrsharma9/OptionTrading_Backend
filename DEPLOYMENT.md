# Deployment

This is a Django ASGI application served by `uvicorn` through `option-server.py`.

## Prepare the server

1. Install Python 3.12, PostgreSQL, and Redis.
2. Create and activate a virtual environment.
3. Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

4. Copy `.env.example` to `.env` on the server and fill in the real values. Do not commit `.env`.

## Required environment

- `SECRET_KEY`
- `DEBUG=False`
- `ALLOWED_HOSTS`
- `CSRF_TRUSTED_ORIGINS`
- `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`
- `REDIS_URL`
- `API_KEY`

For HTTPS behind IIS, Nginx, or another reverse proxy, keep `SECURE_PROXY_SSL_HEADER` support enabled and send `X-Forwarded-Proto: https`.

## Release commands

Run these on every deployment:

```powershell
python manage.py migrate --noinput
python manage.py collectstatic --noinput
python manage.py check --deploy
```

## Start the web process

```powershell
python option-server.py
```

By default the app listens on `0.0.0.0:3030`. Override with:

```powershell
$env:HOST="0.0.0.0"
$env:PORT="3030"
$env:WEB_CONCURRENCY="1"
python option-server.py
```

## Background commands

If live FX sync and auto-expiry must run continuously, run them as separate supervised processes:

```powershell
python manage.py currency_sync
python manage.py auto_expire_fx_options
```

## IIS reverse proxy

The existing `web.config` proxies traffic to `http://127.0.0.1:3030`. Start `option-server.py` on port `3030` and ensure IIS URL Rewrite plus ARR proxy are enabled.
