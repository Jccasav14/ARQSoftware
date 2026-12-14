import os
from fastapi import APIRouter
from app.modules.catalogo import repository

router = APIRouter(prefix="/api/catalogo", tags=["catalogo"])


@router.get("/ping")
async def ping_catalogo():
    productos = repository.listar_productos()
    return {
        "modulo": "catalogo",
        "esquema": "catalogo.*",
        "estado": "ONLINE",
        "totalRegistros": len(productos),
        "stockTotal": sum(p["stock"] for p in productos),
        "pid": os.getpid(),
    }


@router.get("")
async def get_catalogo():
    return repository.listar_productos()
