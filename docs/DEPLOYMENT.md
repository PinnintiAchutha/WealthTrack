# Deployment Guide

## Docker Compose (Production-Style with PostgreSQL 16)
```bash
cp .env.example .env
# Edit .env and set a strong DJANGO_SECRET_KEY and DB_PASSWORD
docker compose up --build -d
```

The container runs `migrate`, `seed_categories`, and exposes WealthTrack on port `8000` with `/health/` healthchecks enabled.
