import time
from datetime import datetime
from app.database.db import get_conn
from app.services import usuarios_service, catalogo_service

def contar_pedidos() -> int:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS total FROM pedidos")
            return int(cur.fetchone()["total"])

def listar_pedidos():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, usuario_id, usuario_nombre, resumen_producto, total, estado, creado_en
                FROM pedidos
                ORDER BY id DESC
                LIMIT 100
                """
            )
            rows = cur.fetchall()
            return [
                {
                    "id": r["id"],
                    "usuarioId": r["usuario_id"],
                    "usuario": r["usuario_nombre"],
                    "producto": r["resumen_producto"],
                    "total": float(r["total"]),
                    "estado": r["estado"],
                    "creadoEn": r["creado_en"],
                }
                for r in rows
            ]

def crear_pedido_carrito(usuario_id: int, items: list):
    inicio = time.perf_counter()

    usuario = usuarios_service.obtener_usuario_por_id(usuario_id)
    if not usuario:
        raise ValueError("Cliente no encontrado")

    if not items:
        raise ValueError("El carrito está vacío")

    detalle_items = []
    total = 0.0
    resumen_partes = []

    for item in items:
        producto_id = int(item["productoId"])
        cantidad = max(1, int(item.get("cantidad", 1)))
        producto = catalogo_service.descontar_stock(producto_id, cantidad=cantidad)
        if not producto:
            raise ValueError(f"Producto {producto_id} no encontrado")

        subtotal = round(producto["precio"] * cantidad, 2)
        total = round(total + subtotal, 2)
        detalle_items.append(
            {
                "productoId": producto["id"],
                "nombre": producto["nombre"],
                "cantidad": cantidad,
                "precio": producto["precio"],
            }
        )
        resumen_partes.append(
            f"{producto['nombre']} x{cantidad}" if cantidad > 1 else producto["nombre"]
        )

    resumen_texto = " + ".join(resumen_partes)
    hora = datetime.now().strftime("%H:%M:%S")

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO pedidos (usuario_id, usuario_nombre, resumen_producto, total, estado, creado_en)
                VALUES (%s, %s, %s, %s, 'Pendiente', %s)
                RETURNING id
                """,
                (usuario["id"], usuario["nombre"], resumen_texto, total, hora),
            )
            pedido_id = cur.fetchone()["id"]
            cur.executemany(
                """
                INSERT INTO pedido_items (pedido_id, producto_id, nombre, cantidad, precio)
                VALUES (%s, %s, %s, %s, %s)
                """,
                [
                    (pedido_id, it["productoId"], it["nombre"], it["cantidad"], it["precio"])
                    for it in detalle_items
                ],
            )
            cur.execute("SELECT COUNT(*) AS total FROM pedidos")
            total_pedidos = int(cur.fetchone()["total"])

    tiempo_interno_ms = round((time.perf_counter() - inicio) * 1000, 3)

    return {
        "pedido": {
            "id": pedido_id,
            "usuarioId": usuario["id"],
            "usuario": usuario["nombre"],
            "items": detalle_items,
            "producto": resumen_texto,
            "total": total,
            "estado": "Pendiente",
            "creadoEn": hora,
        },
        "tiempoInternoMs": tiempo_interno_ms,
        "totalPedidos": total_pedidos,
    }

def crear_pedido_rapido():
    inicio = time.perf_counter()

    usuario = usuarios_service.obtener_usuario_aleatorio()
    producto_sel = catalogo_service.obtener_producto_aleatorio()
    producto = catalogo_service.descontar_stock(producto_sel["id"], cantidad=1)
    hora = datetime.now().strftime("%H:%M:%S")

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO pedidos (usuario_id, usuario_nombre, resumen_producto, total, estado, creado_en)
                VALUES (%s, %s, %s, %s, 'Pendiente', %s)
                RETURNING id
                """,
                (usuario["id"], usuario["nombre"], producto["nombre"], producto["precio"], hora),
            )
            pedido_id = cur.fetchone()["id"]
            cur.execute(
                """
                INSERT INTO pedido_items (pedido_id, producto_id, nombre, cantidad, precio)
                VALUES (%s, %s, %s, 1, %s)
                """,
                (pedido_id, producto["id"], producto["nombre"], producto["precio"]),
            )
            cur.execute("SELECT COUNT(*) AS total FROM pedidos")
            total_pedidos = int(cur.fetchone()["total"])

    tiempo_interno_ms = round((time.perf_counter() - inicio) * 1000, 3)

    return {
        "pedido": {
            "id": pedido_id,
            "usuarioId": usuario["id"],
            "usuario": usuario["nombre"],
            "producto": producto["nombre"],
            "total": producto["precio"],
            "stockRestante": producto["stock"],
            "estado": "Pendiente",
            "creadoEn": hora,
        },
        "tiempoInternoMs": tiempo_interno_ms,
        "totalPedidos": total_pedidos,
    }

def actualizar_estado_pedido(pedido_id: int, nuevo_estado: str):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE pedidos
                SET estado = %s
                WHERE id = %s
                RETURNING id, usuario_id, usuario_nombre, resumen_producto, total, estado, creado_en
                """,
                (nuevo_estado, pedido_id),
            )
            r = cur.fetchone()
            if not r:
                return None
            return {
                "id": r["id"],
                "usuarioId": r["usuario_id"],
                "usuario": r["usuario_nombre"],
                "producto": r["resumen_producto"],
                "total": float(r["total"]),
                "estado": r["estado"],
                "creadoEn": r["creado_en"],
            }
