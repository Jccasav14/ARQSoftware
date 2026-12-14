import React, { useEffect, useState } from 'react';

export default function PedidosView() {
  const [pedidos, setPedidos] = useState([]);
  const [cargando, setCargando] = useState(true);

  const cargar = async () => {
    try {
      const resp = await fetch('/api/pedidos', { cache: 'no-store' });
      if (resp.ok) setPedidos(await resp.json());
    } finally {
      setCargando(false);
    }
  };

  useEffect(() => {
    cargar();
  }, []);

  const marcarEntregado = async (id) => {
    try {
      const resp = await fetch(`/api/pedidos/${id}/estado`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ estado: 'Entregado' }),
      });
      if (resp.ok) cargar();
    } catch {
    }
  };

  return (
    <section>
      <div className="view-header">
        <div>
          <h1 className="view-title">Pedidos</h1>
          <p className="view-sub">Cola de órdenes en tiempo real.</p>
        </div>
        <button type="button" className="btn-ghost" onClick={cargar}>
          Actualizar
        </button>
      </div>

      <div className="surface-card">
        <table className="data-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Hora</th>
              <th>Cliente</th>
              <th>Detalle</th>
              <th>Total</th>
              <th>Estado</th>
              <th>Acción</th>
            </tr>
          </thead>
          <tbody>
            {cargando ? (
              <tr>
                <td colSpan="7" style={{ color: 'var(--text-muted)' }}>
                  Cargando pedidos...
                </td>
              </tr>
            ) : pedidos.length === 0 ? (
              <tr>
                <td colSpan="7" style={{ color: 'var(--text-muted)' }}>
                  Sin pedidos registrados.
                </td>
              </tr>
            ) : (
              pedidos.map((p) => (
                <tr key={p.id}>
                  <td className="mono">#{p.id}</td>
                  <td className="mono">{p.creadoEn}</td>
                  <td>{p.usuario}</td>
                  <td>{p.producto}</td>
                  <td className="mono">${Number(p.total).toFixed(2)}</td>
                  <td>
                    <span
                      className={`badge ${
                        p.estado === 'Entregado' ? 'green' : 'amber'
                      }`}
                    >
                      {p.estado || 'Pendiente'}
                    </span>
                  </td>
                  <td>
                    {p.estado !== 'Entregado' ? (
                      <button
                        type="button"
                        className="btn-ghost"
                        onClick={() => marcarEntregado(p.id)}
                      >
                        Marcar entregado
                      </button>
                    ) : (
                      <span style={{ color: 'var(--text-muted)', fontSize: '12px' }}>
                        Completado
                      </span>
                    )}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
