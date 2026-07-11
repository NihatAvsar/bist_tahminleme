# Deployment

Development:

```bash
docker compose -f docker-compose.dev.yml up --build
```

Production taslak:

```bash
docker compose -f docker-compose.prod.yml up --build -d
```

Production compose içinde frontend, backend, MySQL, Redis ve Nginx vardır.

Migration:

```bash
cd apps/api
alembic upgrade head
python -m app.db.bootstrap
```
