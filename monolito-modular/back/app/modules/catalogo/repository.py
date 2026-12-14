from app.shared.db import get_conn


def _map(row):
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
                "SELECT id, nombre, categoria, precio, stock, imagen FROM catalogo.productos ORDER BY id ASC"
            )
            return [_map(r) for r in cur.fetchall()]


def buscar_aleatorio():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, nombre, categoria, precio, stock, imagen FROM catalogo.productos ORDER BY RANDOM() LIMIT 1"
            )
            return _map(cur.fetchone())


def descontar_stock(producto_id: int, cantidad: int = 1):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, nombre, categoria, precio, stock, imagen FROM catalogo.productos WHERE id = %s",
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
                UPDATE catalogo.productos
                SET stock = %s
                WHERE id = %s
                RETURNING id, nombre, categoria, precio, stock, imagen
                """,
                (nuevo_stock, producto_id),
            )
            return _map(cur.fetchone())
