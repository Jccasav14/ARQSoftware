import React, { useEffect, useState } from 'react';

export default function ReportesView() {
  const [resumen, setResumen] = useState(null);
  const [ocupado, setOcupado] = useState(null);
  const [mensaje, setMensaje] = useState(null);

  const cargar = async () => {
    try {
      const resp = await fetch('/api/reportes/resumen', { cache: 'no-store' });
      if (resp.ok) setResumen(await resp.json());
    } catch {
    }
  };

  useEffect(() => {
    cargar();
  }, []);

  const ejecutarCierre = async () => {
    setOcupado('cpu');
    setMensaje('Procesando cierre contable (bloqueo de CPU en el proceso único)...');
    try {
      const resp = await fetch('/api/reportes/pesado', { cache: 'no-store' });
      const data = await resp.json();
      setMensaje(`Cierre completado en ${data.duracionMs} ms.`);
    } catch {
      setMensaje('El proceso no respondió.');
    } finally {
      setOcupado(null);
    }
  };

  const cargarCache = async () => {
    setOcupado('ram');
    try {
      const resp = await fetch('/api/reportes/ram', { cache: 'no-store' });
      const data = await resp.json();
      setMensaje(`Caché acumulada: +${data.fugaAproximadaMB} MB · RAM actual: ${data.ramMB} MB.`);
      await cargar();
    } catch {
      setMensaje('No se pudo cargar el histórico.');
    } finally {
      setOcupado(null);
    }
  };

  const exportarPdf = async () => {
    setOcupado('crash');
    try {
      await fetch('/api/reportes/crash', { cache: 'no-store' });
      setMensaje('Error fatal en exportación PDF. Todo el monolito se ha detenido.');
    } catch {
      setMensaje('El servidor ya se encuentra caído.');
    } finally {
      setOcupado(null);
    }
  };

  return (
    <section>
      <div className="view-header">
        <div>
          <h1 className="view-title">Reportes</h1>
          <p className="view-sub">Módulo secundario acoplado al mismo proceso de la tienda.</p>
        </div>
        <button type="button" className="btn-ghost" onClick={cargar}>
          Actualizar
        </button>
      </div>

      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-label">Ingresos</div>
          <div className="kpi-value mono">
            ${resumen ? resumen.totalIngresos.toFixed(2) : '0.00'}
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Pedidos</div>
          <div className="kpi-value mono">{resumen ? resumen.totalPedidos : 0}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Ticket Promedio</div>
          <div className="kpi-value mono">
            ${resumen ? resumen.ticketPromedio.toFixed(2) : '0.00'}
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Más Vendido</div>
          <div className="kpi-value" style={{ fontSize: '18px', marginTop: '10px' }}>
            {resumen ? resumen.topProducto : '—'}
          </div>
        </div>
      </div>

      <div className="actions-grid-3">
        <div className="op-card">
          <div>
            <h3 className="op-title">Cierre Contable</h3>
            <p className="op-desc">Cálculo síncrono pesado (~1.8 s) que bloquea el event loop.</p>
          </div>
          <button
            type="button"
            className="btn-warn"
            disabled={ocupado !== null}
            onClick={ejecutarCierre}
          >
            {ocupado === 'cpu' ? 'Calculando...' : 'Generar Cierre'}
          </button>
        </div>

        <div className="op-card">
          <div>
            <h3 className="op-title">Histórico en Caché</h3>
            <p className="op-desc">Retiene +30 MB en memoria global sin liberación.</p>
          </div>
          <button
            type="button"
            className="btn-warn"
            disabled={ocupado !== null}
            onClick={cargarCache}
          >
            {ocupado === 'ram' ? 'Cargando...' : 'Cargar +30 MB'}
          </button>
        </div>

        <div className="op-card">
          <div>
            <h3 className="op-title">Exportar Facturación PDF</h3>
            <p className="op-desc">Simula fallo fatal no capturado (Punto Único de Falla).</p>
          </div>
          <button
            type="button"
            className="btn-danger"
            disabled={ocupado !== null}
            onClick={exportarPdf}
          >
            {ocupado === 'crash' ? 'Exportando...' : 'Exportar PDF'}
          </button>
        </div>
      </div>

      {mensaje && (
        <div
          className="surface-card surface-pad mono"
          style={{ marginTop: '18px', fontSize: '13px', color: 'var(--text-secondary)' }}
        >
          {mensaje}
        </div>
      )}
    </section>
  );
}
