from app.shared.db import get_conn


def registrar_proyeccion_venta(orden_id: int, items: list, hora: str):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.executemany(
                """
                INSERT INTO reportes.ventas_proyeccion (orden_id, producto_nombre, cantidad, subtotal, creado_en)
                VALUES (%s, %s, %s, %s, %s)
                """,
                [
                    (orden_id, it["nombre"], it["cantidad"], it["subtotal"], hora)
                    for it in items
                ],
            )


def obtener_metricas_proyeccion():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    COUNT(DISTINCT orden_id) AS total_pedidos,
                    COALESCE(SUM(subtotal), 0) AS total_ingresos
                FROM reportes.ventas_proyeccion
                """
            )
            stats = cur.fetchone()

            cur.execute(
                """
                SELECT producto_nombre, SUM(cantidad) AS vendidos
                FROM reportes.ventas_proyeccion
                GROUP BY producto_nombre
                ORDER BY vendidos DESC
                LIMIT 1
                """
            )
            top = cur.fetchone()

    total_pedidos = int(stats["total_pedidos"])
    total_ingresos = round(float(stats["total_ingresos"]), 2)
    ticket = round(total_ingresos / total_pedidos, 2) if total_pedidos else 0.0

    return {
        "totalIngresos": total_ingresos,
        "totalPedidos": total_pedidos,
        "ticketPromedio": ticket,
        "topProducto": top["producto_nombre"] if top else "—",
    }
