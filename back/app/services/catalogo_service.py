from app.database.db import get_conn

def _normalizar_producto(row):
    if not row:
        return None
    return {
        "id": row["id"],
        "nombre": row["nombre"],
        "categoria": row["categoria"],
        "precio": float(row["precio"]),
        "stock": int(row["stock"]),
        "imagen": row["imagen"],
    }

def listar_productos():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, nombre, categoria, precio, stock, imagen FROM productos ORDER BY id ASC"
            )
            return [_normalizar_producto(r) for r in cur.fetchall()]

def obtener_producto_por_id(producto_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, nombre, categoria, precio, stock, imagen FROM productos WHERE id = %s",
                (producto_id,),
            )
            return _normalizar_producto(cur.fetchone())

def obtener_producto_aleatorio():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, nombre, categoria, precio, stock, imagen FROM productos ORDER BY RANDOM() LIMIT 1"
            )
            return _normalizar_producto(cur.fetchone())

def descontar_stock(producto_id: int, cantidad: int = 1):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, nombre, categoria, precio, stock, imagen FROM productos WHERE id = %s",
                (producto_id,),
            )
            prod = cur.fetchone()
            if not prod:
                return None

            nuevo_stock = int(prod["stock"])
            if nuevo_stock < cantidad:
                nuevo_stock += 50
            nuevo_stock -= cantidad

            cur.execute(
                """
                UPDATE productos
                SET stock = %s
                WHERE id = %s
                RETURNING id, nombre, categoria, precio, stock, imagen
                """,
                (nuevo_stock, producto_id),
            )
            return _normalizar_producto(cur.fetchone())
