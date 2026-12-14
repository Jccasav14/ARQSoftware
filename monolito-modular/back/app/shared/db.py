import os
import psycopg
from psycopg.rows import dict_row

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://campus:campus123@localhost:5434/campus_cafe_modular",
)


def get_conn():
    return psycopg.connect(DATABASE_URL, row_factory=dict_row, autocommit=True)


def init_modular_schemas():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE SCHEMA IF NOT EXISTS usuarios;
                CREATE SCHEMA IF NOT EXISTS catalogo;
                CREATE SCHEMA IF NOT EXISTS pedidos;
                CREATE SCHEMA IF NOT EXISTS reportes;

                CREATE TABLE IF NOT EXISTS usuarios.clientes (
                    id SERIAL PRIMARY KEY,
                    nombre VARCHAR(120) NOT NULL,
                    email VARCHAR(160) NOT NULL,
                    rol VARCHAR(40) NOT NULL DEFAULT 'Estudiante'
                );

                CREATE TABLE IF NOT EXISTS catalogo.productos (
                    id SERIAL PRIMARY KEY,
                    nombre VARCHAR(120) NOT NULL,
                    categoria VARCHAR(50) NOT NULL,
                    precio NUMERIC(10, 2) NOT NULL,
                    stock INTEGER NOT NULL DEFAULT 0,
                    imagen VARCHAR(255) NOT NULL
                );

                CREATE TABLE IF NOT EXISTS pedidos.ordenes (
                    id SERIAL PRIMARY KEY,
                    cliente_id INTEGER NOT NULL,
                    cliente_nombre VARCHAR(120) NOT NULL,
                    resumen_producto TEXT NOT NULL,
                    total NUMERIC(10, 2) NOT NULL,
                    estado VARCHAR(30) NOT NULL DEFAULT 'Pendiente',
                    creado_en VARCHAR(20) NOT NULL
                );

                CREATE TABLE IF NOT EXISTS pedidos.orden_items (
                    id SERIAL PRIMARY KEY,
                    orden_id INTEGER NOT NULL REFERENCES pedidos.ordenes(id) ON DELETE CASCADE,
                    producto_id INTEGER NOT NULL,
                    nombre VARCHAR(120) NOT NULL,
                    cantidad INTEGER NOT NULL,
                    precio NUMERIC(10, 2) NOT NULL
                );

                CREATE TABLE IF NOT EXISTS reportes.ventas_proyeccion (
                    id SERIAL PRIMARY KEY,
                    orden_id INTEGER NOT NULL,
                    producto_nombre VARCHAR(120) NOT NULL,
                    cantidad INTEGER NOT NULL,
                    subtotal NUMERIC(10, 2) NOT NULL,
                    creado_en VARCHAR(20) NOT NULL
                );
                """
            )

            cur.execute("SELECT COUNT(*) AS total FROM usuarios.clientes")
            if cur.fetchone()["total"] == 0:
                cur.executemany(
                    "INSERT INTO usuarios.clientes (nombre, email, rol) VALUES (%s, %s, %s)",
                    [
                        ("Ana Morales", "ana.morales@campus.edu", "Estudiante"),
                        ("Carlos Mendoza", "carlos.mendoza@campus.edu", "Docente"),
                        ("Lucía Herrera", "lucia.herrera@campus.edu", "Estudiante"),
                        ("Mateo Vargas", "mateo.vargas@campus.edu", "Estudiante"),
                        ("Sofía Ríos", "sofia.rios@campus.edu", "Administrativo"),
                    ],
                )

            cur.execute("SELECT COUNT(*) AS total FROM catalogo.productos")
            if cur.fetchone()["total"] == 0:
                cur.executemany(
                    """
                    INSERT INTO catalogo.productos (nombre, categoria, precio, stock, imagen)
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

            cur.execute("SELECT COUNT(*) AS total FROM pedidos.ordenes")
            if cur.fetchone()["total"] == 0:
                cur.execute(
                    """
                    INSERT INTO pedidos.ordenes (cliente_id, cliente_nombre, resumen_producto, total, estado, creado_en)
                    VALUES (1, 'Ana Morales', 'Latte Vainilla + Croissant Mantequilla', 6.70, 'Entregado', '09:15:20')
                    RETURNING id
                    """
                )
                oid = cur.fetchone()["id"]
                cur.executemany(
                    """
                    INSERT INTO pedidos.orden_items (orden_id, producto_id, nombre, cantidad, precio)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    [
                        (oid, 2, "Latte Vainilla", 1, 3.80),
                        (oid, 5, "Croissant Mantequilla", 1, 2.90),
                    ],
                )
                cur.executemany(
                    """
                    INSERT INTO reportes.ventas_proyeccion (orden_id, producto_nombre, cantidad, subtotal, creado_en)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    [
                        (oid, "Latte Vainilla", 1, 3.80, "09:15:20"),
                        (oid, "Croissant Mantequilla", 1, 2.90, "09:15:20"),
                    ],
                )
