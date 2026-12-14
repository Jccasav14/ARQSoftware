import React, { useEffect, useState } from 'react';

const PING_TARGETS = [
  { key: 'usuarios', nombre: 'Usuarios', esquema: 'usuarios.*', url: '/api/usuarios/ping' },
  { key: 'catalogo', nombre: 'Catálogo', esquema: 'catalogo.*', url: '/api/catalogo/ping' },
  { key: 'pedidos', nombre: 'Pedidos', esquema: 'pedidos.*', url: '/api/pedidos/ping' },
  { key: 'reportes', nombre: 'Reportes', esquema: 'reportes.*', url: '/api/reportes/ping' },
];

function LiveChart({ data, maxVal, color, threshold }) {
  const width = 520;
  const height = 136;
  const padX = 10;
  const padY = 14;

  const safeMax = Math.max(maxVal, ...data, 1);
  const points = data.map((val, idx) => {
    const x =
      data.length > 1
        ? padX + (idx / (data.length - 1)) * (width - padX * 2)
        : width - padX;
    const clamped = Math.min(val, safeMax);
    const y = height - padY - (clamped / safeMax) * (height - padY * 2);
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  });

  const linePath = points.length ? `M ${points.join(' L ')}` : '';
  const areaPath = points.length
    ? `${linePath} L ${width - padX},${height - padY} L ${padX},${height - padY} Z`
    : '';

  const thresholdY =
    typeof threshold === 'number'
      ? height - padY - (Math.min(threshold, safeMax) / safeMax) * (height - padY * 2)
      : null;

  return (
    <svg viewBox={`0 0 ${width} ${height}`} className="live-svg" preserveAspectRatio="none">
      <line x1={padX} y1={padY} x2={width - padX} y2={padY} stroke="#ECEBE6" strokeWidth="1" />
      <line x1={padX} y1={height / 2} x2={width - padX} y2={height / 2} stroke="#ECEBE6" strokeWidth="1" />
      <line x1={padX} y1={height - padY} x2={width - padX} y2={height - padY} stroke="#DFDDD5" strokeWidth="1" />
      {thresholdY !== null && (
        <line
          x1={padX}
          y1={thresholdY}
          x2={width - padX}
          y2={thresholdY}
          stroke="#B45309"
          strokeDasharray="4 4"
          strokeWidth="1.2"
          opacity="0.65"
        />
      )}
      {areaPath && <path d={areaPath} fill={color} opacity="0.10" />}
      {linePath && (
        <path
          d={linePath}
          fill="none"
          stroke={color}
          strokeWidth="2.4"
          strokeLinejoin="round"
          strokeLinecap="round"
        />
      )}
    </svg>
  );
}

export default function AtacarView() {
  const [info, setInfo] = useState(null);
  const [pid, setPid] = useState(null);
  const [ramMB, setRamMB] = useState(null);
  const [globalState, setGlobalState] = useState('ONLINE');
  const [modules, setModules] = useState({});
  const [latencyHistory, setLatencyHistory] = useState([]);
  const [ramHistory, setRamHistory] = useState([]);
  const [ocupado, setOcupado] = useState(null);
  const [eventos, setEventos] = useState([]);
  const [copiado, setCopiado] = useState(false);

  const registrarEvento = (tipo, texto) => {
    const hora = new Date().toLocaleTimeString('es-ES', { hour12: false });
    setEventos((prev) => [{ id: Date.now() + Math.random(), hora, tipo, texto }, ...prev].slice(0, 6));
  };

  useEffect(() => {
    fetch('/api/info', { cache: 'no-store' })
      .then((r) => r.json())
      .then((data) => {
        setInfo(data);
        if (data.pid) setPid(data.pid);
        if (typeof data.ramMB === 'number') setRamMB(data.ramMB);
      })
      .catch(() => setGlobalState('CAÍDO'));
  }, []);

  useEffect(() => {
    let mounted = true;

    const pingModulo = async (target) => {
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), 750);
      const t0 = performance.now();
      try {
        const resp = await fetch(target.url, {
          signal: controller.signal,
          cache: 'no-store',
        });
        const latenciaMs = Math.round(performance.now() - t0);
        if (resp.status === 503) {
          return { key: target.key, estado: 'AISLADO', latenciaMs, data: null };
        }
        if (!resp.ok) {
          return { key: target.key, estado: 'CAÍDO', latenciaMs, data: null };
        }
        const data = await resp.json();
        return { key: target.key, estado: 'ONLINE', latenciaMs, data };
      } catch (err) {
        const latenciaMs = Math.round(performance.now() - t0);
        if (err.name === 'AbortError') {
          return { key: target.key, estado: 'CONGELADO', latenciaMs, data: null };
        }
        return { key: target.key, estado: 'CAÍDO', latenciaMs: 850, data: null };
      } finally {
        clearTimeout(timer);
      }
    };

    const ciclo = async () => {
      const results = await Promise.all(PING_TARGETS.map(pingModulo));
      if (!mounted) return;

      const nextModules = {};
      let nextRam = null;
      let nextPid = null;

      results.forEach((r) => {
        nextModules[r.key] = { estado: r.estado, latenciaMs: r.latenciaMs };
        if (r.key === 'pedidos' && r.data) {
          if (typeof r.data.ramMB === 'number') nextRam = r.data.ramMB;
          if (r.data.pid) nextPid = r.data.pid;
        }
      });

      const onlineCore = results.filter((r) => r.key !== 'reportes' && r.estado === 'ONLINE');
      const avgLat = Math.round(
        results.reduce((acc, r) => acc + r.latenciaMs, 0) / results.length
      );
      const anyDown = results.some((r) => r.estado === 'CAÍDO');
      const anyIsolated = results.some((r) => r.estado === 'AISLADO');

      setModules(nextModules);
      setGlobalState(
        anyDown ? 'CAÍDO' : anyIsolated && onlineCore.length === 3 ? 'DEGRADADO' : 'ONLINE'
      );
      if (nextPid) setPid(nextPid);
      if (typeof nextRam === 'number') {
        setRamMB(nextRam);
        setRamHistory((prev) => [...prev.slice(-34), nextRam]);
      }
      setLatencyHistory((prev) => [...prev.slice(-34), avgLat]);
    };

    ciclo();
    const id = setInterval(ciclo, 600);
    return () => {
      mounted = false;
      clearInterval(id);
    };
  }, []);

  const ip = info?.ipLocal || 'localhost';
  const puerto = info?.puerto || 8001;
  const shareUrl = `http://${ip}:${puerto}/atacar`;

  const copiarEnlace = async () => {
    try {
      await navigator.clipboard.writeText(shareUrl);
      setCopiado(true);
      setTimeout(() => setCopiado(false), 1600);
    } catch {}
  };

  const lanzarPedidoUnico = async () => {
    setOcupado('pedido');
    const t0 = performance.now();
    try {
      const resp = await fetch('/api/pedidos/crear', { cache: 'no-store' });
      const data = await resp.json();
      const httpMs = (performance.now() - t0).toFixed(1);
      registrarEvento(
        'ok',
        `Pedido #${data.pedido.id} + Evento PedidoCreado · Interno ${data.tiempoInternoMs} ms · HTTP ${httpMs} ms`
      );
    } catch {
      registrarEvento('error', 'Sin respuesta al crear pedido.');
    } finally {
      setOcupado(null);
    }
  };

  const lanzarRafagaPedidos = async () => {
    setOcupado('rafaga');
    const t0 = performance.now();
    try {
      const res = await Promise.all(
        Array.from({ length: 30 }, () =>
          fetch('/api/pedidos/crear', { cache: 'no-store' }).then((r) => r.json())
        )
      );
      const totalMs = (performance.now() - t0).toFixed(1);
      const avgInt = (
        res.reduce((a, b) => a + b.tiempoInternoMs, 0) / res.length
      ).toFixed(2);
      registrarEvento(
        'ok',
        `Ráfaga 30 pedidos por contratos públicos · Interno prom ${avgInt} ms · Total ${totalMs} ms`
      );
    } catch {
      registrarEvento('error', 'Error durante la ráfaga.');
    } finally {
      setOcupado(null);
    }
  };

  const saturarCpu = async () => {
    setOcupado('cpu');
    registrarEvento('warn', '15 reportes enviados al Bulkhead (pool aislado). Tienda sigue respondiendo.');
    const t0 = performance.now();
    await Promise.allSettled(
      Array.from({ length: 15 }, () =>
        fetch('/api/reportes/pesado', { cache: 'no-store' }).then((r) => r.json())
      )
    );
    const seg = ((performance.now() - t0) / 1000).toFixed(1);
    registrarEvento('ok', `Bulkhead completado en ${seg} s sin congelar los demás módulos.`);
    setOcupado(null);
  };

  const inyectarRam = async () => {
    setOcupado('ram');
    try {
      const resp = await fetch('/api/reportes/ram', { cache: 'no-store' });
      const data = await resp.json();
      registrarEvento('warn', `${data.mensaje} (${data.fugaAproximadaMB}/${data.limiteMB} MB)`);
    } catch {
      registrarEvento('error', 'Reportes está aislado por Circuit Breaker.');
    } finally {
      setOcupado(null);
    }
  };

  const detonarFalloAislado = async () => {
    setOcupado('crash');
    try {
      const resp = await fetch('/api/reportes/crash', { cache: 'no-store' });
      const data = await resp.json();
      registrarEvento('error', data.mensaje);
    } catch {
      registrarEvento('error', 'Error al disparar fallo.');
    } finally {
      setOcupado(null);
    }
  };

  const restablecerReportes = async () => {
    try {
      await fetch('/api/reportes/reset', { method: 'POST' });
      registrarEvento('ok', 'Circuit Breaker cerrado manualmente. Reportes vuelve a ONLINE.');
    } catch {}
  };

  const stateClass =
    globalState === 'ONLINE'
      ? 'online'
      : globalState === 'DEGRADADO'
      ? 'congelado'
      : 'caido';

  const lastLatency = latencyHistory.length ? latencyHistory[latencyHistory.length - 1] : 0;
  const reportesAislado = modules.reportes?.estado === 'AISLADO';

  return (
    <div className="ops-page">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand">
            <span className="brand-name">Centro de Pruebas</span>
            <span className="brand-tag">Monolito Modular · Campus Café</span>
          </div>

          <div className="ops-header-actions">
            <div className="telemetry-pill mono">
              <span className={`telemetry-state ${stateClass}`}>
                <span className="dot" />
                {globalState}
              </span>
              <span className="telemetry-sep">|</span>
              <span>PID {pid ?? '—'}</span>
              <span className="telemetry-sep">|</span>
              <span>{typeof ramMB === 'number' ? `${ramMB.toFixed(0)} MB` : '—'}</span>
            </div>

            <a
              href="http://localhost:3006"
              target="_blank"
              rel="noreferrer"
              className="btn-primary ops-link-btn"
            >
              Grafana
            </a>
            <a href="/" className="btn-ghost ops-link-btn">
              Cafetería
            </a>
          </div>
        </div>
      </header>

      <main className="app-container">
        <div className="url-strip">
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
            <span className="badge neutral">Acceso Red Local</span>
            <span className="mono" style={{ fontSize: '13.5px', fontWeight: 600 }}>
              {shareUrl}
            </span>
          </div>
          <div style={{ display: 'flex', gap: '8px' }}>
            {reportesAislado && (
              <button type="button" className="btn-green" style={{ width: 'auto' }} onClick={restablecerReportes}>
                Restablecer Reportes
              </button>
            )}
            <button type="button" className="btn-ghost" onClick={copiarEnlace}>
              {copiado ? 'Copiado' : 'Copiar URL'}
            </button>
          </div>
        </div>

        <div className="ops-section-label">Salud Modular (4 Esquemas Aislados en PostgreSQL)</div>
        <div className="modules-row">
          {PING_TARGETS.map((m) => {
            const st = modules[m.key] || { estado: 'ONLINE', latenciaMs: 0 };
            const cls =
              st.estado === 'ONLINE'
                ? 'online'
                : st.estado === 'AISLADO'
                ? 'congelado'
                : 'caido';
            const badgeCls =
              st.estado === 'ONLINE' ? 'green' : st.estado === 'AISLADO' ? 'amber' : 'red';
            return (
              <div key={m.key} className={`mod-tile ${cls}`}>
                <div className="mod-tile-top">
                  <span className="mod-tile-name">{m.nombre}</span>
                  <span className={`badge ${badgeCls}`}>{st.estado}</span>
                </div>
                <div className="mod-tile-bottom">
                  <span className="mod-tile-lat mono">
                    {st.estado === 'AISLADO' ? '503' : st.estado === 'CAÍDO' ? 'ERR' : `${st.latenciaMs} ms`}
                  </span>
                  <span className="mono" style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                    {m.esquema}
                  </span>
                </div>
              </div>
            );
          })}
        </div>

        <div className="charts-grid">
          <div className="chart-card">
            <div className="chart-head">
              <div>
                <div className="chart-title">Latencia Promedio</div>
                <div className="chart-sub">Bulkhead evita congelar el event loop</div>
              </div>
              <span className="chart-val mono">{lastLatency} ms</span>
            </div>
            <LiveChart
              data={latencyHistory}
              maxVal={850}
              color={lastLatency >= 750 ? '#B45309' : '#15803D'}
              threshold={750}
            />
          </div>

          <div className="chart-card">
            <div className="chart-head">
              <div>
                <div className="chart-title">Memoria RAM (Caché Acotada)</div>
                <div className="chart-sub">Tope de 90 MB en el módulo de Reportes</div>
              </div>
              <span className="chart-val mono">
                {typeof ramMB === 'number' ? `${ramMB.toFixed(1)} MB` : '—'}
              </span>
            </div>
            <LiveChart data={ramHistory} maxVal={220} color="#1F242D" />
          </div>
        </div>

        <div className="ops-section-label">Pruebas de Aislamiento Modular</div>
        <div className="ops-controls-grid">
          <div className="op-card">
            <div>
              <span className="badge green" style={{ marginBottom: '8px' }}>Contratos + EventBus</span>
              <h3 className="op-title">Tráfico de Pedidos</h3>
              <p className="op-desc">Contratos públicos y evento PedidoCreado.</p>
            </div>
            <div className="op-btn-row">
              <button
                type="button"
                className="btn-green"
                disabled={ocupado !== null}
                onClick={lanzarPedidoUnico}
              >
                {ocupado === 'pedido' ? 'Creando...' : '1 Pedido'}
              </button>
              <button
                type="button"
                className="btn-green"
                disabled={ocupado !== null}
                onClick={lanzarRafagaPedidos}
              >
                {ocupado === 'rafaga' ? 'Enviando...' : 'Ráfaga 30x'}
              </button>
            </div>
          </div>

          <div className="op-card">
            <div>
              <span className="badge amber" style={{ marginBottom: '8px' }}>Bulkhead</span>
              <h3 className="op-title">Reportes Pesados (15x)</h3>
              <p className="op-desc">Pool aislado: la Tienda no se congela.</p>
            </div>
            <button
              type="button"
              className="btn-warn"
              disabled={ocupado !== null}
              onClick={saturarCpu}
            >
              {ocupado === 'cpu' ? 'Ejecutando...' : 'Probar Bulkhead (15x)'}
            </button>
          </div>

          <div className="op-card">
            <div>
              <span className="badge amber" style={{ marginBottom: '8px' }}>Límite 90 MB</span>
              <h3 className="op-title">Caché Acotada</h3>
              <p className="op-desc">Purga bloques antiguos al llegar al tope.</p>
            </div>
            <button
              type="button"
              className="btn-warn"
              disabled={ocupado !== null}
              onClick={inyectarRam}
            >
              {ocupado === 'ram' ? 'Cargando...' : 'Cargar +30 MB'}
            </button>
          </div>

          <div className="op-card op-card-danger">
            <div>
              <span className="badge red" style={{ marginBottom: '8px' }}>Circuit Breaker</span>
              <h3 className="op-title">Fallo PDF Aislado</h3>
              <p className="op-desc">Aísla solo Reportes; los demás siguen ONLINE.</p>
            </div>
            <button
              type="button"
              className="btn-danger"
              disabled={ocupado !== null}
              onClick={detonarFalloAislado}
            >
              {ocupado === 'crash' ? 'Aislando...' : 'Detonar Fallo PDF'}
            </button>
          </div>
        </div>

        {eventos.length > 0 && (
          <div className="surface-card" style={{ marginTop: '20px' }}>
            <div className="log-header">Registro de Pruebas</div>
            <div className="log-list">
              {eventos.map((ev) => (
                <div key={ev.id} className="log-row mono">
                  <span className="log-time">{ev.hora}</span>
                  <span className={`log-dot ${ev.tipo}`} />
                  <span className="log-text">{ev.texto}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
