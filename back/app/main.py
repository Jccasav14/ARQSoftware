import os
import socket
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import List

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from prometheus_client import Counter, Gauge, Histogram, CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel

from app.database.db import init_db
from app.services import (
    usuarios_service,
    catalogo_service,
    pedidos_service,
    reportes_service,
)

PUERTO = 8000
PROJECT_ROOT = Path(__file__).resolve().parents[2]
FRONT_DIST_DIR = PROJECT_ROOT / "front" / "dist"

HTTP_REQUESTS = Counter(
    "monolito_http_requests_total",
    "Total de peticiones HTTP recibidas por módulo",
    ["modulo", "method", "status"],
)

HTTP_DURATION = Histogram(
    "monolito_http_request_duration_seconds",
    "Duración de peticiones HTTP por módulo en segundos",
    ["modulo"],
    buckets=(0.002, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)

RAM_GAUGE = Gauge(
    "monolito_ram_mb",
    "Consumo actual de RAM del proceso único en MB",
)

PEDIDOS_TOTAL_GAUGE = Gauge(
    "monolito_pedidos_total",
    "Cantidad total de pedidos en la BD compartida PostgreSQL",
)

PEDIDO_INTERNO_MS_GAUGE = Gauge(
    "monolito_pedido_interno_ms",
    "Tiempo interno en Python del último pedido creado (ms)",
)

FUGA_RAM_BLOQUES_GAUGE = Gauge(
    "monolito_fuga_ram_bloques",
    "Bloques de 30 MB retenidos por fuga de memoria",
)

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

@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    RAM_GAUGE.set(reportes_service.obtener_ram_mb())
    PEDIDOS_TOTAL_GAUGE.set(pedidos_service.contar_pedidos())
    yield

class NuevoUsuarioBody(BaseModel):
    nombre: str
    email: str
    rol: str = "Estudiante"

class ItemCarritoBody(BaseModel):
    productoId: int
    cantidad: int = 1

class NuevoPedidoBody(BaseModel):
    usuarioId: int
    items: List[ItemCarritoBody]

class EstadoPedidoBody(BaseModel):
    estado: str

def detectar_ip_local() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        try:
            ip = socket.gethostbyname(socket.gethostname())
        except Exception:
            ip = "127.0.0.1"
    finally:
        s.close()
    return ip

app = FastAPI(
    title="Campus Café — Monolito Tradicional",
    version="3.0.0",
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
    FUGA_RAM_BLOQUES_GAUGE.set(reportes_service.obtener_bloques_fuga())
    try:
        PEDIDOS_TOTAL_GAUGE.set(pedidos_service.contar_pedidos())
    except Exception:
        pass
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.get("/api/info")
async def obtener_info():
    return {
        "ipLocal": detectar_ip_local(),
        "puerto": PUERTO,
        "pid": os.getpid(),
        "ramMB": reportes_service.obtener_ram_mb(),
    }

@app.get("/api/usuarios/ping")
async def ping_usuarios():
    return {
        "modulo": "usuarios",
        "estado": "ONLINE",
        "totalRegistros": len(usuarios_service.listar_usuarios()),
        "pid": os.getpid(),
    }

@app.get("/api/catalogo/ping")
async def ping_catalogo():
    productos = catalogo_service.listar_productos()
    return {
        "modulo": "catalogo",
        "estado": "ONLINE",
        "totalRegistros": len(productos),
        "stockTotal": sum(p["stock"] for p in productos),
        "pid": os.getpid(),
    }

@app.get("/api/pedidos/ping")
async def ping_pedidos():
    return {
        "modulo": "pedidos",
        "estado": "ONLINE",
        "totalPedidos": pedidos_service.contar_pedidos(),
        "ramMB": reportes_service.obtener_ram_mb(),
        "pid": os.getpid(),
    }

@app.get("/api/reportes/ping")
async def ping_reportes():
    return {
        "modulo": "reportes",
        "estado": "ONLINE",
        "pid": os.getpid(),
    }

@app.get("/api/usuarios")
async def get_usuarios():
    return usuarios_service.listar_usuarios()

@app.post("/api/usuarios")
async def post_usuario(body: NuevoUsuarioBody):
    if not body.nombre.strip() or not body.email.strip():
        raise HTTPException(status_code=400, detail="Nombre y correo son requeridos")
    return usuarios_service.crear_usuario(body.nombre, body.email, body.rol)

@app.get("/api/catalogo")
async def get_catalogo():
    return catalogo_service.listar_productos()

@app.get("/api/pedidos")
async def get_pedidos():
    return pedidos_service.listar_pedidos()

@app.post("/api/pedidos")
async def post_pedido(body: NuevoPedidoBody):
    try:
        items_dict = [item.model_dump() for item in body.items]
        res = pedidos_service.crear_pedido_carrito(body.usuarioId, items_dict)
        PEDIDO_INTERNO_MS_GAUGE.set(res["tiempoInternoMs"])
        PEDIDOS_TOTAL_GAUGE.set(res["totalPedidos"])
        return res
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.patch("/api/pedidos/{pedido_id}/estado")
async def patch_estado_pedido(pedido_id: int, body: EstadoPedidoBody):
    actualizado = pedidos_service.actualizar_estado_pedido(pedido_id, body.estado)
    if not actualizado:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    return actualizado

@app.get("/api/pedidos/crear")
async def crear_pedido_rapido():
    res = pedidos_service.crear_pedido_rapido()
    PEDIDO_INTERNO_MS_GAUGE.set(res["tiempoInternoMs"])
    PEDIDOS_TOTAL_GAUGE.set(res["totalPedidos"])
    return res

@app.get("/api/reportes/resumen")
async def get_resumen_reportes():
    return reportes_service.obtener_resumen_ventas()

@app.get("/api/reportes/pesado")
async def reporte_pesado():
    return reportes_service.generar_reporte_pesado()

@app.get("/api/reportes/ram")
async def reporte_ram():
    res = reportes_service.consumir_memoria()
    RAM_GAUGE.set(res["ramMB"])
    FUGA_RAM_BLOQUES_GAUGE.set(res["bloquesRetenidos"])
    return res

@app.get("/api/reportes/crash")
async def reporte_crash():
    return reportes_service.exportar_pdf_con_bug()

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
