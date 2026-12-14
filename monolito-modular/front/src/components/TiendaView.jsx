import React, { useEffect, useState } from 'react';

const CATEGORIAS = ['Todos', 'Café', 'Frío', 'Panadería', 'Comida'];

export default function TiendaView() {
  const [productos, setProductos] = useState([]);
  const [usuarios, setUsuarios] = useState([]);
  const [categoria, setCategoria] = useState('Todos');
  const [usuarioId, setUsuarioId] = useState('');
  const [carrito, setCarrito] = useState([]);
  const [enviando, setEnviando] = useState(false);
  const [feedback, setFeedback] = useState(null);

  const cargarDatos = async () => {
    try {
      const [resCat, resUsr] = await Promise.all([
        fetch('/api/catalogo', { cache: 'no-store' }),
        fetch('/api/usuarios', { cache: 'no-store' }),
      ]);
      if (resCat.ok) setProductos(await resCat.json());
      if (resUsr.ok) {
        const lista = await resUsr.json();
        setUsuarios(lista);
        if (!usuarioId && lista.length > 0) setUsuarioId(String(lista[0].id));
      }
    } catch {
    }
  };

  useEffect(() => {
    cargarDatos();
  }, []);

  const agregarAlCarrito = (producto) => {
    setCarrito((prev) => {
      const existe = prev.find((i) => i.productoId === producto.id);
      if (existe) {
        return prev.map((i) =>
          i.productoId === producto.id ? { ...i, cantidad: i.cantidad + 1 } : i
        );
      }
      return [
        ...prev,
        {
          productoId: producto.id,
          nombre: producto.nombre,
          precio: producto.precio,
          cantidad: 1,
        },
      ];
    });
  };

  const cambiarCantidad = (productoId, delta) => {
    setCarrito((prev) =>
      prev
        .map((i) =>
          i.productoId === productoId ? { ...i, cantidad: i.cantidad + delta } : i
        )
        .filter((i) => i.cantidad > 0)
    );
  };

  const total = carrito.reduce((acc, i) => acc + i.precio * i.cantidad, 0);

  const confirmarPedido = async () => {
    if (!carrito.length || !usuarioId) return;
    setEnviando(true);
    setFeedback(null);
    const t0 = performance.now();
    try {
      const resp = await fetch('/api/pedidos', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          usuarioId: Number(usuarioId),
          items: carrito.map((i) => ({
            productoId: i.productoId,
            cantidad: i.cantidad,
          })),
        }),
      });
      if (!resp.ok) throw new Error('Error al crear pedido');
      const data = await resp.json();
      const httpMs = (performance.now() - t0).toFixed(1);
      setCarrito([]);
      setFeedback({
        ok: true,
        texto: `Pedido #${data.pedido.id} registrado · Interno ${data.tiempoInternoMs} ms · HTTP ${httpMs} ms`,
      });
      await cargarDatos();
    } catch {
      setFeedback({
        ok: false,
        texto: 'No se pudo procesar el pedido. El servidor está congelado o caído.',
      });
    } finally {
      setEnviando(false);
    }
  };

  const filtrados =
    categoria === 'Todos'
      ? productos
      : productos.filter((p) => p.categoria === categoria);

  return (
    <section>
      <div className="view-header">
        <div>
          <h1 className="view-title">Catálogo</h1>
          <p className="view-sub">Base de datos PostgreSQL compartida con descuento inmediato de stock.</p>
        </div>

        <div className="filter-pills">
          {CATEGORIAS.map((cat) => (
            <button
              key={cat}
              type="button"
              className={`filter-pill ${categoria === cat ? 'active' : ''}`}
              onClick={() => setCategoria(cat)}
            >
              {cat}
            </button>
          ))}
        </div>
      </div>

      <div className="store-layout">
        <div className="products-grid">
          {filtrados.map((prod) => (
            <article key={prod.id} className="product-card">
              <div className="product-img-wrap">
                <img
                  src={prod.imagen}
                  alt={prod.nombre}
                  className="product-img"
                  loading="lazy"
                />
              </div>
              <div className="product-body">
                <div className="product-meta">
                  <span>{prod.categoria}</span>
                  <span className="mono">Stock {prod.stock}</span>
                </div>
                <h3 className="product-name">{prod.nombre}</h3>
                <div className="product-foot">
                  <span className="product-price mono">${prod.precio.toFixed(2)}</span>
                  <button
                    type="button"
                    className="btn-add"
                    onClick={() => agregarAlCarrito(prod)}
                  >
                    Agregar
                  </button>
                </div>
              </div>
            </article>
          ))}
        </div>

        <aside className="cart-card">
          <h2 className="cart-title">Nuevo Pedido</h2>

          <div>
            <label className="field-label" htmlFor="cliente-select">
              Cliente
            </label>
            <select
              id="cliente-select"
              className="select-input"
              value={usuarioId}
              onChange={(e) => setUsuarioId(e.target.value)}
            >
              {usuarios.map((u) => (
                <option key={u.id} value={u.id}>
                  {u.nombre} ({u.rol})
                </option>
              ))}
            </select>
          </div>

          <div className="cart-items">
            {carrito.length === 0 ? (
              <div className="cart-empty">Selecciona productos del catálogo</div>
            ) : (
              carrito.map((item) => (
                <div key={item.productoId} className="cart-row">
                  <div>
                    <div className="cart-row-name">{item.nombre}</div>
                    <div className="cart-row-price mono">
                      ${(item.precio * item.cantidad).toFixed(2)}
                    </div>
                  </div>
                  <div className="qty-controls">
                    <button
                      type="button"
                      className="qty-btn"
                      onClick={() => cambiarCantidad(item.productoId, -1)}
                    >
                      -
                    </button>
                    <span className="mono">{item.cantidad}</span>
                    <button
                      type="button"
                      className="qty-btn"
                      onClick={() => cambiarCantidad(item.productoId, 1)}
                    >
                      +
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>

          <div className="cart-total-row">
            <span className="cart-total-label">Total</span>
            <span className="cart-total-value mono">${total.toFixed(2)}</span>
          </div>

          <button
            type="button"
            className="btn-primary"
            disabled={carrito.length === 0 || enviando}
            onClick={confirmarPedido}
          >
            {enviando ? 'Procesando...' : 'Confirmar Pedido'}
          </button>

          {feedback && (
            <div className={`toast-inline mono ${feedback.ok ? '' : 'error'}`}>
              {feedback.texto}
            </div>
          )}
        </aside>
      </div>
    </section>
  );
}
