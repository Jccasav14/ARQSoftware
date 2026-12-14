import React, { useEffect, useState } from 'react';

const PING_TARGETS = [
  { key: 'usuarios', nombre: 'Usuarios', url: '/api/usuarios/ping' },
  { key: 'catalogo', nombre: 'Catálogo', url: '/api/catalogo/ping' },
  { key: 'pedidos', nombre: 'Pedidos', url: '/api/pedidos/ping' },
  { key: 'reportes', nombre: 'Reportes', url: '/api/reportes/ping' },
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
    <svg
      viewBox={`0 0 ${width} ${height}`}
      className="live-svg"
      preserveAspectRatio="none"
    >
      <line
        x1={padX}
        y1={padY}
        x2={width - padX}
        y2={padY}
        stroke="#ECEBE6"
        strokeWidth="1"
      />
      <line
        x1={padX}
        y1={height / 2}
        x2={width - padX}
        y2={height / 2}
        stroke="#ECEBE6"
        strokeWidth="1"
      />
      <line
        x1={padX}
        y1={height - padY}
        x2={width - padX}
        y2={height - padY}
        stroke="#DFDDD5"
        strokeWidth="1"
      />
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

      const avgLat = Math.round(
        results.reduce((acc, r) => acc + r.latenciaMs, 0) / results.length
      );
      const anyDown = results.some((r) => r.estado === 'CAÍDO');
      const anyFrozen = results.some((r) => r.estado === 'CONGELADO');

      setModules(nextModules);
      setGlobalState(anyDown ? 'CAÍDO' : anyFrozen ? 'CONGELADO' : 'ONLINE');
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
  const puerto = info?.puerto || 8000;
  const shareUrl = `http://${ip}:${puerto}/atacar`;

  const copiarEnlace = async () => {
    try {
      await navigator.clipboard.writeText(shareUrl);
      setCopiado(true);
      setTimeout(() => setCopiado(false), 1600);
    } catch {
    }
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
        `Pedido #${data.pedido.id} creado · Interno ${data.tiempoInternoMs} ms · HTTP ${httpMs} ms`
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
        `Ráfaga 30 pedidos completada · Interno prom ${avgInt} ms · Total ${totalMs} ms`
      );
    } catch {
      registrarEvento('error', 'Ráfaga interrumpida: el monolito no respondió.');
    } finally {
      setOcupado(null);
    }
  };

  const saturarCpu = async () => {
    setOcupado('cpu');
    registrarEvento('warn', 'Bloqueo CPU iniciado: 15 reportes síncronos en cola...');
    const t0 = performance.now();
    await Promise.allSettled(
      Array.from({ length: 15 }, () =>
        fetch('/api/reportes/pesado', { cache: 'no-store' }).then((r) => r.json())
      )
    );
    const seg = ((performance.now() - t0) / 1000).toFixed(1);
    registrarEvento('warn', `Bloqueo CPU finalizado en ${seg} s.`);
    setOcupado(null);
  };

  const inyectarRam = async () => {
    setOcupado('ram');
    try {
      const resp = await fetch('/api/reportes/ram', { cache: 'no-store' });
      const data = await resp.json();
      registrarEvento('warn', `+30 MB retenidos · RAM actual del proceso: ${data.ramMB} MB`);
    } catch {
      registrarEvento('error', 'No se pudo inyectar memoria.');
    } finally {
      setOcupado(null);
    }
  };

  const detonarCrash = async () => {
    setOcupado('crash');
    try {
      await fetch('/api/reportes/crash', { cache: 'no-store' });
      registrarEvento('error', 'Crash fatal ejecutado (os._exit(1)). Proceso detenido.');
    } catch {
      registrarEvento('error', 'El servidor ya se encuentra caído.');
    } finally {
      setOcupado(null);
    }
  };

  const stateClass =
    globalState === 'ONLINE'
      ? 'online'
      : globalState === 'CONGELADO'
      ? 'congelado'
      : 'caido';

  const lastLatency = latencyHistory.length
    ? latencyHistory[latencyHistory.length - 1]
    : 0;

  return (
    <div className="ops-page">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand">
            <span className="brand-name">Centro de Pruebas</span>
            <span className="brand-tag">Monolito · Campus Café</span>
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
              href="http://localhost:3005"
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
          <button type="button" className="btn-ghost" onClick={copiarEnlace}>
            {copiado ? 'Copiado' : 'Copiar URL'}
          </button>
        </div>

        
        <div className="ops-section-label">Salud de los 4 Módulos (Proceso Único)</div>
        <div className="modules-row">
          {PING_TARGETS.map((m) => {
            const st = modules[m.key] || { estado: 'ONLINE', latenciaMs: 0 };
            const cls =
              st.estado === 'ONLINE'
                ? 'online'
                : st.estado === 'CONGELADO'
                ? 'congelado'
                : 'caido';
            const badgeCls =
              st.estado === 'ONLINE' ? 'green' : st.estado === 'CONGELADO' ? 'amber' : 'red';
            return (
              <div key={m.key} className={`mod-tile ${cls}`}>
                <div className="mod-tile-top">
                  <span className="mod-tile-name">{m.nombre}</span>
                  <span className={`badge ${badgeCls}`}>{st.estado}</span>
                </div>
                <div className="mod-tile-bottom">
                  <span className="mod-tile-lat mono">
                    {st.estado === 'CAÍDO'
                      ? 'ERR'
                      : st.estado === 'CONGELADO'
                      ? `>${st.latenciaMs} ms`
                      : `${st.latenciaMs} ms`}
                  </span>
                  <span className="mono" style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                    {m.url}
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
                <div className="chart-sub">Umbral de congelamiento: 750 ms</div>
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
                <div className="chart-title">Memoria RAM del Proceso</div>
                <div className="chart-sub">Compartida por toda la aplicación</div>
              </div>
              <span className="chart-val mono">
                {typeof ramMB === 'number' ? `${ramMB.toFixed(1)} MB` : '—'}
              </span>
            </div>
            <LiveChart data={ramHistory} maxVal={220} color="#1F242D" />
          </div>
        </div>

        
        <div className="ops-section-label">Simulación de Carga y Fallos</div>
        <div className="ops-controls-grid">
          <div className="op-card">
            <div>
              <span className="badge green" style={{ marginBottom: '8px' }}>Ventaja</span>
              <h3 className="op-title">Tráfico de Pedidos</h3>
              <p className="op-desc">Llamadas directas en el mismo proceso y BD.</p>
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
              <span className="badge amber" style={{ marginBottom: '8px' }}>CPU</span>
              <h3 className="op-title">Bloqueo Event Loop</h3>
              <p className="op-desc">15 reportes pesados que congelan toda la app.</p>
            </div>
            <button
              type="button"
              className="btn-warn"
              disabled={ocupado !== null}
              onClick={saturarCpu}
            >
              {ocupado === 'cpu' ? 'Saturando CPU...' : 'Saturar CPU (15x)'}
            </button>
          </div>

          <div className="op-card">
            <div>
              <span className="badge amber" style={{ marginBottom: '8px' }}>Memoria</span>
              <h3 className="op-title">Fuga de RAM</h3>
              <p className="op-desc">Retiene +30 MB globales sin liberación.</p>
            </div>
            <button
              type="button"
              className="btn-warn"
              disabled={ocupado !== null}
              onClick={inyectarRam}
            >
              {ocupado === 'ram' ? 'Inyectando...' : 'Inyectar +30 MB'}
            </button>
          </div>

          <div className="op-card op-card-danger">
            <div>
              <span className="badge red" style={{ marginBottom: '8px' }}>Punto Único de Falla</span>
              <h3 className="op-title">Bug Fatal PDF</h3>
              <p className="op-desc">Termina el proceso único y tumba los 4 módulos.</p>
            </div>
            <button
              type="button"
              className="btn-danger"
              disabled={ocupado !== null}
              onClick={detonarCrash}
            >
              {ocupado === 'crash' ? 'Detonando...' : 'Detonar Crash'}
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
