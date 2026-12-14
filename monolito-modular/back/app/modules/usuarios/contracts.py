from app.modules.usuarios import repository


def obtener_cliente_publico(cliente_id: int):
    row = repository.buscar_por_id(cliente_id)
    if not row:
        return None
    return {"id": row["id"], "nombre": row["nombre"], "rol": row["rol"]}


def obtener_cliente_aleatorio_publico():
    row = repository.buscar_aleatorio()
    if not row:
        return None
    return {"id": row["id"], "nombre": row["nombre"], "rol": row["rol"]}


def contar_clientes_publico() -> int:
    return repository.contar_clientes()
