import os
import sys
import time
import threading
from app.database.db import get_conn

_fuga_memoria_global = []

def obtener_ram_mb() -> float:
    if sys.platform.startswith("linux") and os.path.exists("/proc/self/status"):
        try:
            with open("/proc/self/status", "r", encoding="utf-8") as f:
                for line in f:
                    if line.startswith("VmRSS:"):
                        kb = int(line.split()[1])
                        return round(kb / 1024.0, 2)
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
            if psapi.GetProcessMemoryInfo(
                handle, ctypes.byref(counters), counters.cb
            ):
                return round(counters.WorkingSetSize / (1024 * 1024), 2)
        except Exception:
            pass

    try:
        import resource

        usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        if sys.platform == "darwin":
            return round(usage / (1024 * 1024), 2)
        return round(usage / 1024.0, 2)
    except Exception:
        pass

    mb_fuga = len(_fuga_memoria_global) * 30.0
    return round(35.0 + mb_fuga, 2)

def obtener_bloques_fuga() -> int:
    return len(_fuga_memoria_global)

def obtener_resumen_ventas():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    COUNT(*) AS total_pedidos,
                    COALESCE(SUM(total), 0) AS total_ingresos,
                    COALESCE(AVG(total), 0) AS ticket_promedio,
                    COUNT(*) FILTER (WHERE estado = 'Pendiente') AS pendientes
                FROM pedidos
                """
            )
            stats = cur.fetchone()

            cur.execute("SELECT COUNT(*) AS total_clientes FROM usuarios")
            total_clientes = int(cur.fetchone()["total_clientes"])

            cur.execute(
                """
                SELECT nombre, SUM(cantidad) AS vendidos
                FROM pedido_items
                GROUP BY nombre
                ORDER BY vendidos DESC
                LIMIT 1
                """
            )
            top = cur.fetchone()

    return {
        "totalIngresos": round(float(stats["total_ingresos"]), 2),
        "totalPedidos": int(stats["total_pedidos"]),
        "ticketPromedio": round(float(stats["ticket_promedio"]), 2),
        "pendientes": int(stats["pendientes"]),
        "totalClientes": total_clientes,
        "topProducto": top["nombre"] if top else "—",
        "bloquesCacheMB": len(_fuga_memoria_global) * 30,
        "ramMB": obtener_ram_mb(),
    }

def generar_reporte_pesado():
    inicio = time.perf_counter()
    fin = time.time() + 1.8
    while time.time() < fin:
        pass
    duracion_ms = round((time.perf_counter() - inicio) * 1000, 2)

    return {
        "modulo": "reportes",
        "estado": "completado",
        "mensaje": "Cierre contable generado (bloqueó el event loop único).",
        "duracionMs": duracion_ms,
        "pid": os.getpid(),
    }

def consumir_memoria():
    tamano_bytes = 30 * 1024 * 1024
    bloque = [bytearray(b"\x01" * tamano_bytes)]
    _fuga_memoria_global.append(bloque)

    return {
        "modulo": "reportes",
        "mensaje": "Histórico cargado en caché (+30 MB retenidos en memoria).",
        "bloquesRetenidos": len(_fuga_memoria_global),
        "fugaAproximadaMB": len(_fuga_memoria_global) * 30,
        "ramMB": obtener_ram_mb(),
        "pid": os.getpid(),
    }

def exportar_pdf_con_bug():
    threading.Timer(0.08, lambda: os._exit(1)).start()
    return {
        "modulo": "reportes",
        "estado": "crash_programado",
        "mensaje": "Error fatal en exportación PDF. Terminando proceso completo...",
        "pid": os.getpid(),
    }
