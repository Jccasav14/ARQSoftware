import os
import psycopg
from psycopg.rows import dict_row

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://campus:campus123@localhost:5433/campus_cafe",
)

def get_conn():
    return psycopg.connect(DATABASE_URL, row_factory=dict_row, autocommit=True)

def init_db():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS usuarios (
                    id SERIAL PRIMARY KEY,
                    nombre VARCHAR(120) NOT NULL,
                    email VARCHAR(160) NOT NULL,
                    rol VARCHAR(40) NOT NULL DEFAULT 'Estudiante'
                );

                CREATE TABLE IF NOT EXISTS productos (
                    id SERIAL PRIMARY KEY,
                    nombre VARCHAR(120) NOT NULL,
                    categoria VARCHAR(50) NOT NULL,
                    precio NUMERIC(10, 2) NOT NULL,
                    stock INTEGER NOT NULL DEFAULT 0,
                    imagen VARCHAR(255) NOT NULL
                );

                CREATE TABLE IF NOT EXISTS pedidos (
                    id SERIAL PRIMARY KEY,
                    usuario_id INTEGER NOT NULL REFERENCES usuarios(id),
                    usuario_nombre VARCHAR(120) NOT NULL,
                    resumen_producto TEXT NOT NULL,
                    total NUMERIC(10, 2) NOT NULL,
                    estado VARCHAR(30) NOT NULL DEFAULT 'Pendiente',
                    creado_en VARCHAR(20) NOT NULL
                );

                CREATE TABLE IF NOT EXISTS pedido_items (
                    id SERIAL PRIMARY KEY,
                    pedido_id INTEGER NOT NULL REFERENCES pedidos(id) ON DELETE CASCADE,
                    producto_id INTEGER NOT NULL REFERENCES productos(id),
                    nombre VARCHAR(120) NOT NULL,
                    cantidad INTEGER NOT NULL,
                    precio NUMERIC(10, 2) NOT NULL
                );
                """
            )

            cur.execute("SELECT COUNT(*) AS total FROM usuarios")
            if cur.fetchone()["total"] == 0:
                cur.executemany(
                    "INSERT INTO usuarios (nombre, email, rol) VALUES (%s, %s, %s)",
                    [
                        ("Ana Morales", "ana.morales@campus.edu", "Estudiante"),
                        ("Carlos Mendoza", "carlos.mendoza@campus.edu", "Docente"),
                        ("Lucía Herrera", "lucia.herrera@campus.edu", "Estudiante"),
                        ("Mateo Vargas", "mateo.vargas@campus.edu", "Estudiante"),
                        ("Sofía Ríos", "sofia.rios@campus.edu", "Administrativo"),
                    ],
                )

            cur.execute("SELECT COUNT(*) AS total FROM productos")
            if cur.fetchone()["total"] == 0:
                cur.executemany(
                    """
                    INSERT INTO productos (nombre, categoria, precio, stock, imagen)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    [
                        ("Espresso Doble", "Café", 2.50, 45, "/images/espresso.jpg"),
                        ("Latte Vainilla", "Café", 3.80, 38, "/images/latte.jpg"),
                        ("Cold Brew", "Frío", 4.20, 30, "/images/coldbrew.jpg"),
                        ("Matcha Latte", "Frío", 4.50, 25, "/images/matcha.jpg"),
                        ("Croissant Mantequilla", "Panadería", 2.90, 32, "/images/croissant.jpg"),
                        ("Sándwich Club", "Comida", 5.50, 22, "/images/sandwich.jpg"),
                    ],
                )

            cur.execute("SELECT COUNT(*) AS total FROM pedidos")
            if cur.fetchone()["total"] == 0:
                cur.execute("SELECT id, nombre FROM usuarios ORDER BY id ASC LIMIT 2")
                u_rows = cur.fetchall()
                cur.execute("SELECT id, nombre, precio FROM productos ORDER BY id ASC LIMIT 5")
                p_rows = cur.fetchall()

                if len(u_rows) >= 2 and len(p_rows) >= 5:
                    cur.execute(
                        """
                        INSERT INTO pedidos (usuario_id, usuario_nombre, resumen_producto, total, estado, creado_en)
                        VALUES (%s, %s, %s, %s, %s, %s) RETURNING id
                        """,
                        (
                            u_rows[0]["id"],
                            u_rows[0]["nombre"],
                            f"{p_rows[1]['nombre']} + {p_rows[4]['nombre']}",
                            float(p_rows[1]["precio"]) + float(p_rows[4]["precio"]),
                            "Entregado",
                            "09:15:20",
                        ),
                    )
                    pid1 = cur.fetchone()["id"]
                    cur.executemany(
                        """
                        INSERT INTO pedido_items (pedido_id, producto_id, nombre, cantidad, precio)
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        [
                            (pid1, p_rows[1]["id"], p_rows[1]["nombre"], 1, p_rows[1]["precio"]),
                            (pid1, p_rows[4]["id"], p_rows[4]["nombre"], 1, p_rows[4]["precio"]),
                        ],
                    )

                    cur.execute(
                        """
                        INSERT INTO pedidos (usuario_id, usuario_nombre, resumen_producto, total, estado, creado_en)
                        VALUES (%s, %s, %s, %s, %s, %s) RETURNING id
                        """,
                        (
                            u_rows[1]["id"],
                            u_rows[1]["nombre"],
                            f"{p_rows[0]['nombre']} x2",
                            float(p_rows[0]["precio"]) * 2,
                            "Pendiente",
                            "09:42:10",
                        ),
                    )
                    pid2 = cur.fetchone()["id"]
                    cur.execute(
                        """
                        INSERT INTO pedido_items (pedido_id, producto_id, nombre, cantidad, precio)
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (pid2, p_rows[0]["id"], p_rows[0]["nombre"], 2, p_rows[0]["precio"]),
                    )
