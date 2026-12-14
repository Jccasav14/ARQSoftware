# Campus Café — Traditional Monolithic Architecture

Full-stack web application demonstrating a Traditional Monolithic Architecture (`1x Deploy`) with FastAPI, React, PostgreSQL, Prometheus, and Grafana.

## Architecture Overview

- Single backend process (`--workers 1`, port `8000`) serving both the REST API and compiled frontend (`front/dist`).
- Single shared PostgreSQL database accessed directly by all coupled modules (`Usuarios`, `Catálogo`, `Pedidos`, `Reportes`).
- Prometheus metrics exposed at `/metrics` and visualized in a pre-provisioned Grafana dashboard.
- Separate load testing and fault simulation console at `/atacar`.

## Running the Project

1. Start PostgreSQL, Prometheus, and Grafana:

```bash
docker compose up -d
```

2. Build the frontend:

```bash
cd front
npm install
npm run build
```

3. Install backend dependencies and start the monolith:

```bash
cd back
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1
```

## Endpoints

- Main App: `http://localhost:8000`
- Testing & Monitoring Console: `http://localhost:8000/atacar`
- Grafana Dashboard: `http://localhost:3005`
- Prometheus Targets: `http://localhost:9090/targets`
