import os
from fastapi import APIRouter, HTTPException
from app.modules.reportes import service

router = APIRouter(prefix="/api/reportes", tags=["reportes"])


@router.get("/ping")
async def ping_reportes():
    if service.circuito_abierto():
        raise HTTPException(
            status_code=503,
            detail=f"Circuit Breaker abierto ({service.segundos_restantes_circuito()}s)",
        )
    return {
        "modulo": "reportes",
        "esquema": "reportes.*",
        "estado": "ONLINE",
        "pid": os.getpid(),
    }


@router.get("/resumen")
async def get_resumen():
    if service.circuito_abierto():
        raise HTTPException(status_code=503, detail="Módulo Reportes temporalmente aislado")
    return service.obtener_resumen()


@router.get("/pesado")
async def get_pesado():
    if service.circuito_abierto():
        raise HTTPException(status_code=503, detail="Módulo Reportes temporalmente aislado")
    return await service.generar_reporte_pesado_aislado()


@router.get("/ram")
async def get_ram():
    if service.circuito_abierto():
        raise HTTPException(status_code=503, detail="Módulo Reportes temporalmente aislado")
    return service.consumir_memoria_acotada()


@router.get("/crash")
async def get_crash():
    return service.exportar_pdf_con_fallo_aislado()


@router.post("/reset")
async def post_reset():
    service.restablecer_circuito()
    return {"modulo": "reportes", "estado": "ONLINE"}
