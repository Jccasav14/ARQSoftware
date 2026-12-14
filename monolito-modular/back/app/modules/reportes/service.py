import asyncio
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from app.modules.reportes import repository
from app.modules.usuarios.contracts import contar_clientes_publico
from app.shared.metrics import RAM_GAUGE, REPORTES_CIRCUIT_OPEN_GAUGE

_reportes_pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="reportes-bulkhead")
_cache_acotada = []
MAX_BLOQUES_CACHE = 3

_circuit_open_until = 0.0


def obtener_ram_mb() -> float:
    if sys.platform.startswith("linux") and os.path.exists("/proc/self/status"):
        try:
            with open("/proc/self/status", "r", encoding="utf-8") as f:
                for line in f:
                    if line.startswith("VmRSS:"):
                        return round(int(line.split()[1]) / 1024.0, 2)
        except Exception:
            pass

    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes

            class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
                _fields_ = [
                    ("cb", wintypes.DWORD),
                    ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t),
                ]

            counters = PROCESS_MEMORY_COUNTERS()
            counters.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
            kernel32 = ctypes.windll.kernel32
            psapi = ctypes.windll.psapi
            kernel32.GetCurrentProcess.restype = wintypes.HANDLE
            psapi.GetProcessMemoryInfo.argtypes = [
                wintypes.HANDLE,
                ctypes.POINTER(PROCESS_MEMORY_COUNTERS),
                wintypes.DWORD,
            ]
            psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
            handle = kernel32.GetCurrentProcess()
            if psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
                return round(counters.WorkingSetSize / (1024 * 1024), 2)
        except Exception:
            pass

    try:
        import resource

        usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return round(usage / (1024 * 1024), 2) if sys.platform == "darwin" else round(usage / 1024.0, 2)
    except Exception:
        return round(35.0 + len(_cache_acotada) * 30.0, 2)


def circuito_abierto() -> bool:
    abierto = time.time() < _circuit_open_until
    REPORTES_CIRCUIT_OPEN_GAUGE.set(1 if abierto else 0)
    return abierto


def segundos_restantes_circuito() -> int:
    return max(0, int(_circuit_open_until - time.time()))


def restablecer_circuito():
    global _circuit_open_until
    _circuit_open_until = 0.0
    REPORTES_CIRCUIT_OPEN_GAUGE.set(0)


def on_pedido_creado(payload: dict):
    repository.registrar_proyeccion_venta(
        payload["ordenId"],
        payload["items"],
        payload["hora"],
    )


def obtener_resumen():
    datos = repository.obtener_metricas_proyeccion()
    datos["totalClientes"] = contar_clientes_publico()
    datos["bloquesCacheMB"] = len(_cache_acotada) * 30
    datos["limiteCacheMB"] = MAX_BLOQUES_CACHE * 30
    datos["ramMB"] = obtener_ram_mb()
    datos["circuitOpen"] = circuito_abierto()
    return datos


def _trabajo_pesado_sync():
    inicio = time.perf_counter()
    time.sleep(1.8)
    return round((time.perf_counter() - inicio) * 1000, 2)


async def generar_reporte_pesado_aislado():
    loop = asyncio.get_running_loop()
    duracion_ms = await loop.run_in_executor(_reportes_pool, _trabajo_pesado_sync)
    return {
        "modulo": "reportes",
        "estado": "completado_en_bulkhead",
        "mensaje": "Cierre ejecutado en pool aislado sin bloquear Tienda ni Pedidos.",
        "duracionMs": duracion_ms,
        "pid": os.getpid(),
    }


def consumir_memoria_acotada():
    tamano_bytes = 30 * 1024 * 1024
    bloque = bytearray(b"\x01" * tamano_bytes)
    purgado = False
    if len(_cache_acotada) >= MAX_BLOQUES_CACHE:
        _cache_acotada.pop(0)
        purgado = True
    _cache_acotada.append(bloque)
    ram = obtener_ram_mb()
    RAM_GAUGE.set(ram)
    return {
        "modulo": "reportes",
        "mensaje": (
            "Límite de caché modular alcanzado (90 MB): se purgó el bloque antiguo."
            if purgado
            else "Bloque de +30 MB cargado dentro del límite acotado del módulo."
        ),
        "bloquesRetenidos": len(_cache_acotada),
        "fugaAproximadaMB": len(_cache_acotada) * 30,
        "limiteMB": MAX_BLOQUES_CACHE * 30,
        "ramMB": ram,
        "pid": os.getpid(),
    }


def exportar_pdf_con_fallo_aislado():
    global _circuit_open_until
    try:
        raise RuntimeError("Fallo interno en motor de renderizado PDF")
    except RuntimeError:
        _circuit_open_until = time.time() + 20.0
        REPORTES_CIRCUIT_OPEN_GAUGE.set(1)
        return {
            "modulo": "reportes",
            "estado": "circuit_open",
            "mensaje": "Fallo contenido por Circuit Breaker (20s). Usuarios, Catálogo y Pedidos siguen ONLINE.",
            "pid": os.getpid(),
        }
