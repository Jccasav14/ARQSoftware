import os
from typing import List
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.modules.pedidos import repository, service
from app.modules.reportes.service import obtener_ram_mb

router = APIRouter(prefix="/api/pedidos", tags=["pedidos"])


class ItemCarritoBody(BaseModel):
    productoId: int
    cantidad: int = 1


class NuevoPedidoBody(BaseModel):
    usuarioId: int
    items: List[ItemCarritoBody]


class EstadoBody(BaseModel):
    estado: str


@router.get("/ping")
async def ping_pedidos():
    return {
        "modulo": "pedidos",
        "esquema": "pedidos.*",
        "estado": "ONLINE",
        "totalPedidos": repository.contar_ordenes(),
        "ramMB": obtener_ram_mb(),
        "pid": os.getpid(),
    }


@router.get("")
async def get_pedidos():
    return repository.listar_ordenes()


@router.post("")
async def post_pedido(body: NuevoPedidoBody):
    try:
        items_dict = [i.model_dump() for i in body.items]
        return service.crear_pedido_desde_carrito(body.usuarioId, items_dict)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/crear")
async def get_crear_rapido():
    return service.crear_pedido_rapido()


@router.patch("/{pedido_id}/estado")
async def patch_estado(pedido_id: int, body: EstadoBody):
    actualizado = repository.actualizar_estado(pedido_id, body.estado)
    if not actualizado:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    return actualizado
