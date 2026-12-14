from app.database.db import get_conn

def listar_usuarios():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, nombre, email, rol FROM usuarios ORDER BY id ASC")
            return cur.fetchall()

def obtener_usuario_por_id(usuario_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, nombre, email, rol FROM usuarios WHERE id = %s",
                (usuario_id,),
            )
            return cur.fetchone()

def obtener_usuario_aleatorio():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, nombre, email, rol FROM usuarios ORDER BY RANDOM() LIMIT 1"
            )
            return cur.fetchone()

def crear_usuario(nombre: str, email: str, rol: str = "Estudiante"):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO usuarios (nombre, email, rol)
                VALUES (%s, %s, %s)
                RETURNING id, nombre, email, rol
                """,
                (nombre.strip(), email.strip(), rol.strip() or "Estudiante"),
            )
            return cur.fetchone()
