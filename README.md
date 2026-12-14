# Campus Café — Traditional vs. Modular Monolithic Architecture

Full-stack comparison of two architectural styles implemented over the same university coffee shop domain (`Campus Café`) with FastAPI, React, PostgreSQL, Prometheus, and Grafana.

## Repository Layout

- `monolito/`: Traditional coupled monolith (`1x Deploy`, single shared PostgreSQL schema, shared event loop, single point of failure).
- `monolito-modular/`: Modular monolith (`1x Deploy`, 4 isolated PostgreSQL schemas, public module contracts, in-process EventBus, Bulkhead pool, bounded cache, and Circuit Breaker on Reportes).

## Running Traditional Monolith (`monolito/`)

```bash
cd monolito
docker compose up -d
cd front && npm install && npm run build
cd ../back && pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1
```

- App: `http://localhost:8000`
- Testing Console: `http://localhost:8000/atacar`
- Grafana: `http://localhost:3005`

## Running Modular Monolith (`monolito-modular/`)

```bash
cd monolito-modular
docker compose up -d
cd front && npm install && npm run build
cd ../back && pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8001 --workers 1
```

- App: `http://localhost:8001`
- Testing Console: `http://localhost:8001/atacar`
- Grafana: `http://localhost:3006`
