from app.shared.db import get_conn


def contar_ordenes() -> int:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS total FROM pedidos.ordenes")
            return int(cur.fetchone()["total"])


def listar_ordenes():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, cliente_id, cliente_nombre, resumen_producto, total, estado, creado_en
                FROM pedidos.ordenes
                ORDER BY id DESC
                LIMIT 100
                """
            )
            return [
                {
                    "id": r["id"],
                    "usuarioId": r["cliente_id"],
                    "usuario": r["cliente_nombre"],
                    "producto": r["resumen_producto"],
                    "total": float(r["total"]),
                    "estado": r["estado"],
                    "creadoEn": r["creado_en"],
                }
                for r in cur.fetchall()
            ]


def insertar_orden(cliente_id: int, cliente_nombre: str, resumen: str, total: float, hora: str, items: list):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO pedidos.ordenes (cliente_id, cliente_nombre, resumen_producto, total, estado, creado_en)
                VALUES (%s, %s, %s, %s, 'Pendiente', %s)
                RETURNING id
                """,
                (cliente_id, cliente_nombre, resumen, total, hora),
            )
            orden_id = cur.fetchone()["id"]
            cur.executemany(
                """
                INSERT INTO pedidos.orden_items (orden_id, producto_id, nombre, cantidad, precio)
                VALUES (%s, %s, %s, %s, %s)
                """,
                [
                    (orden_id, it["productoId"], it["nombre"], it["cantidad"], it["precio"])
                    for it in items
                ],
            )
            cur.execute("SELECT COUNT(*) AS total FROM pedidos.ordenes")
            total_ordenes = int(cur.fetchone()["total"])
            return orden_id, total_ordenes


def actualizar_estado(orden_id: int, nuevo_estado: str):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE pedidos.ordenes
                SET estado = %s
                WHERE id = %s
                RETURNING id, cliente_id, cliente_nombre, resumen_producto, total, estado, creado_en
                """,
                (nuevo_estado, orden_id),
            )
            r = cur.fetchone()
            if not r:
                return None
            return {
                "id": r["id"],
                "usuarioId": r["cliente_id"],
                "usuario": r["cliente_nombre"],
                "producto": r["resumen_producto"],
                "total": float(r["total"]),
                "estado": r["estado"],
                "creadoEn": r["creado_en"],
            }
