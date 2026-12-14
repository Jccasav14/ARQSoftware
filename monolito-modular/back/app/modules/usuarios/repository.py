from app.shared.db import get_conn


def listar_clientes():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, nombre, email, rol FROM usuarios.clientes ORDER BY id ASC")
            return cur.fetchall()


def buscar_por_id(cliente_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, nombre, email, rol FROM usuarios.clientes WHERE id = %s",
                (cliente_id,),
            )
            return cur.fetchone()


def buscar_aleatorio():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, nombre, email, rol FROM usuarios.clientes ORDER BY RANDOM() LIMIT 1"
            )
            return cur.fetchone()


def insertar_cliente(nombre: str, email: str, rol: str):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO usuarios.clientes (nombre, email, rol)
                VALUES (%s, %s, %s)
                RETURNING id, nombre, email, rol
                """,
                (nombre.strip(), email.strip(), rol.strip() or "Estudiante"),
            )
            return cur.fetchone()


def contar_clientes() -> int:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS total FROM usuarios.clientes")
            return int(cur.fetchone()["total"])
