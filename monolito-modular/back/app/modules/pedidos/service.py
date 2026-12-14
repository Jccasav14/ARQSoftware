import time
from datetime import datetime
from app.modules.usuarios.contracts import (
    obtener_cliente_publico,
    obtener_cliente_aleatorio_publico,
)
from app.modules.catalogo.contracts import (
    reservar_stock_publico,
    obtener_producto_aleatorio_publico,
)
from app.modules.pedidos import repository
from app.shared.event_bus import event_bus
from app.shared.metrics import (
    EVENTOS_TOTAL_GAUGE,
    PEDIDO_INTERNO_MS_GAUGE,
    PEDIDOS_TOTAL_GAUGE,
)


def crear_pedido_desde_carrito(usuario_id: int, items: list):
    inicio = time.perf_counter()

    cliente = obtener_cliente_publico(usuario_id)
    if not cliente:
        raise ValueError("Cliente no encontrado")
    if not items:
        raise ValueError("El carrito está vacío")

    detalle_items = []
    total = 0.0
    partes = []

    for item in items:
        prod_id = int(item["productoId"])
        cantidad = max(1, int(item.get("cantidad", 1)))
        prod = reservar_stock_publico(prod_id, cantidad=cantidad)
        if not prod:
            raise ValueError(f"Producto {prod_id} no encontrado")

        subtotal = round(prod["precio"] * cantidad, 2)
        total = round(total + subtotal, 2)
        detalle_items.append(
            {
                "productoId": prod["id"],
                "nombre": prod["nombre"],
                "cantidad": cantidad,
                "precio": prod["precio"],
                "subtotal": subtotal,
            }
        )
        partes.append(f"{prod['nombre']} x{cantidad}" if cantidad > 1 else prod["nombre"])

    resumen = " + ".join(partes)
    hora = datetime.now().strftime("%H:%M:%S")
    orden_id, total_ordenes = repository.insertar_orden(
        cliente["id"], cliente["nombre"], resumen, total, hora, detalle_items
    )

    event_bus.publish(
        "PedidoCreado",
        {
            "ordenId": orden_id,
            "resumen": f"Orden #{orden_id} · {resumen} (${total:.2f})",
            "items": detalle_items,
            "hora": hora,
        },
    )

    tiempo_interno_ms = round((time.perf_counter() - inicio) * 1000, 3)
    PEDIDO_INTERNO_MS_GAUGE.set(tiempo_interno_ms)
    PEDIDOS_TOTAL_GAUGE.set(total_ordenes)
    EVENTOS_TOTAL_GAUGE.set(event_bus.total())

    return {
        "pedido": {
            "id": orden_id,
            "usuarioId": cliente["id"],
            "usuario": cliente["nombre"],
            "producto": resumen,
            "total": total,
            "estado": "Pendiente",
            "creadoEn": hora,
        },
        "tiempoInternoMs": tiempo_interno_ms,
        "totalPedidos": total_ordenes,
    }


def crear_pedido_rapido():
    inicio = time.perf_counter()

    cliente = obtener_cliente_aleatorio_publico()
    prod_sel = obtener_producto_aleatorio_publico()
    prod = reservar_stock_publico(prod_sel["id"], cantidad=1)
    hora = datetime.now().strftime("%H:%M:%S")

    detalle_items = [
        {
            "productoId": prod["id"],
            "nombre": prod["nombre"],
            "cantidad": 1,
            "precio": prod["precio"],
            "subtotal": prod["precio"],
        }
    ]
    orden_id, total_ordenes = repository.insertar_orden(
        cliente["id"], cliente["nombre"], prod["nombre"], prod["precio"], hora, detalle_items
    )

    event_bus.publish(
        "PedidoCreado",
        {
            "ordenId": orden_id,
            "resumen": f"Orden #{orden_id} · {prod['nombre']} (${prod['precio']:.2f})",
            "items": detalle_items,
            "hora": hora,
        },
    )

    tiempo_interno_ms = round((time.perf_counter() - inicio) * 1000, 3)
    PEDIDO_INTERNO_MS_GAUGE.set(tiempo_interno_ms)
    PEDIDOS_TOTAL_GAUGE.set(total_ordenes)
    EVENTOS_TOTAL_GAUGE.set(event_bus.total())

    return {
        "pedido": {
            "id": orden_id,
            "usuarioId": cliente["id"],
            "usuario": cliente["nombre"],
            "producto": prod["nombre"],
            "total": prod["precio"],
            "stockRestante": prod["stock"],
            "estado": "Pendiente",
            "creadoEn": hora,
        },
        "tiempoInternoMs": tiempo_interno_ms,
        "totalPedidos": total_ordenes,
    }
