import os
import socket
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from app.shared.db import init_modular_schemas
from app.shared.event_bus import event_bus
from app.shared.metrics import (
    EVENTOS_TOTAL_GAUGE,
    HTTP_DURATION,
    HTTP_REQUESTS,
    PEDIDOS_TOTAL_GAUGE,
    RAM_GAUGE,
    REPORTES_CIRCUIT_OPEN_GAUGE,
)
from app.modules.usuarios.router import router as usuarios_router
from app.modules.catalogo.router import router as catalogo_router
from app.modules.pedidos.router import router as pedidos_router
from app.modules.pedidos import repository as pedidos_repo
from app.modules.reportes.router import router as reportes_router
from app.modules.reportes import service as reportes_service

PUERTO = 8001
PROJECT_ROOT = Path(__file__).resolve().parents[2]
FRONT_DIST_DIR = PROJECT_ROOT / "front" / "dist"


def _clasificar_modulo(path: str) -> str:
    if path.startswith("/api/usuarios"):
        return "usuarios"
    if path.startswith("/api/catalogo"):
        return "catalogo"
    if path.startswith("/api/pedidos"):
        return "pedidos"
    if path.startswith("/api/reportes"):
        return "reportes"
    return "sistema"


def detectar_ip_local() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_modular_schemas()
    event_bus.subscribe("PedidoCreado", reportes_service.on_pedido_creado)
    RAM_GAUGE.set(reportes_service.obtener_ram_mb())
    PEDIDOS_TOTAL_GAUGE.set(pedidos_repo.contar_ordenes())
    REPORTES_CIRCUIT_OPEN_GAUGE.set(0)
    EVENTOS_TOTAL_GAUGE.set(event_bus.total())
    yield


app = FastAPI(
    title="Campus Café — Monolito Modular",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def medir_peticiones_prometheus(request: Request, call_next):
    path = request.url.path
    if not path.startswith("/api/"):
        return await call_next(request)

    modulo = _clasificar_modulo(path)
    inicio = time.perf_counter()
    response = await call_next(request)
    duracion = time.perf_counter() - inicio

    HTTP_REQUESTS.labels(
        modulo=modulo,
        method=request.method,
        status=str(response.status_code),
    ).inc()
    HTTP_DURATION.labels(modulo=modulo).observe(duracion)
    return response


@app.get("/metrics", include_in_schema=False)
async def metrics():
    RAM_GAUGE.set(reportes_service.obtener_ram_mb())
    REPORTES_CIRCUIT_OPEN_GAUGE.set(1 if reportes_service.circuito_abierto() else 0)
    EVENTOS_TOTAL_GAUGE.set(event_bus.total())
    try:
        PEDIDOS_TOTAL_GAUGE.set(pedidos_repo.contar_ordenes())
    except Exception:
        pass
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/api/info")
async def obtener_info():
    return {
        "arquitectura": "Monolito Modular",
        "ipLocal": detectar_ip_local(),
        "puerto": PUERTO,
        "pid": os.getpid(),
        "ramMB": reportes_service.obtener_ram_mb(),
        "eventosRecientes": event_bus.recent(),
    }


@app.get("/api/eventos")
async def obtener_eventos():
    return {"total": event_bus.total(), "recientes": event_bus.recent()}


app.include_router(usuarios_router)
app.include_router(catalogo_router)
app.include_router(pedidos_router)
app.include_router(reportes_router)

assets_dir = FRONT_DIST_DIR / "assets"
if assets_dir.exists():
    app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

images_dir = FRONT_DIST_DIR / "images"
if images_dir.exists():
    app.mount("/images", StaticFiles(directory=str(images_dir)), name="images")


@app.get("/", include_in_schema=False)
async def servir_root():
    index_file = FRONT_DIST_DIR / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return HTMLResponse("<h2>Frontend no compilado</h2>", status_code=503)


@app.get("/{full_path:path}", include_in_schema=False)
async def servir_spa(full_path: str):
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Endpoint API no encontrado")

    candidate = (FRONT_DIST_DIR / full_path).resolve()
    if (
        FRONT_DIST_DIR.exists()
        and str(candidate).startswith(str(FRONT_DIST_DIR.resolve()))
        and candidate.is_file()
    ):
        return FileResponse(str(candidate))

    index_file = FRONT_DIST_DIR / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))

    raise HTTPException(status_code=404, detail="Archivo no encontrado")
