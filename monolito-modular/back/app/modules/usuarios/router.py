import os
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.modules.usuarios import repository

router = APIRouter(prefix="/api/usuarios", tags=["usuarios"])


class NuevoClienteBody(BaseModel):
    nombre: str
    email: str
    rol: str = "Estudiante"


@router.get("/ping")
async def ping_usuarios():
    return {
        "modulo": "usuarios",
        "esquema": "usuarios.*",
        "estado": "ONLINE",
        "totalRegistros": repository.contar_clientes(),
        "pid": os.getpid(),
    }


@router.get("")
async def get_usuarios():
    return repository.listar_clientes()


@router.post("")
async def post_usuario(body: NuevoClienteBody):
    if not body.nombre.strip() or not body.email.strip():
        raise HTTPException(status_code=400, detail="Nombre y correo son requeridos")
    return repository.insertar_cliente(body.nombre, body.email, body.rol)
