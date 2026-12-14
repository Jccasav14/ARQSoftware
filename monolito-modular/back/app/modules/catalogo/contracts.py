from app.modules.catalogo import repository


def reservar_stock_publico(producto_id: int, cantidad: int = 1):
    prod = repository.descontar_stock(producto_id, cantidad=cantidad)
    if not prod:
        return None
    return {
        "id": prod["id"],
        "nombre": prod["nombre"],
        "precio": prod["precio"],
        "stock": prod["stock"],
    }


def obtener_producto_aleatorio_publico():
    prod = repository.buscar_aleatorio()
    if not prod:
        return None
    return {"id": prod["id"], "nombre": prod["nombre"], "precio": prod["precio"]}
