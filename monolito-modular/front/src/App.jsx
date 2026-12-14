import React, { useState } from 'react';
import TiendaView from './components/TiendaView.jsx';
import PedidosView from './components/PedidosView.jsx';
import ClientesView from './components/ClientesView.jsx';
import ReportesView from './components/ReportesView.jsx';
import AtacarView from './components/AtacarView.jsx';

const TABS = [
  { id: 'tienda', label: 'Tienda' },
  { id: 'pedidos', label: 'Pedidos' },
  { id: 'clientes', label: 'Clientes' },
  { id: 'reportes', label: 'Reportes' },
];

function CafeModularApp() {
  const [tab, setTab] = useState('tienda');

  return (
    <div>
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand">
            <span className="brand-name">Campus Café</span>
            <span className="brand-tag">Monolito Modular</span>
          </div>

          <nav className="nav-tabs" aria-label="Navegación principal">
            {TABS.map((t) => (
              <button
                key={t.id}
                type="button"
                className={`nav-tab ${tab === t.id ? 'active' : ''}`}
                onClick={() => setTab(t.id)}
              >
                {t.label}
              </button>
            ))}
          </nav>

          <div className="topbar-right">
            <span className="topbar-status">Abierto · Modular</span>
          </div>
        </div>
      </header>

      <main className="app-container">
        {tab === 'tienda' && <TiendaView />}
        {tab === 'pedidos' && <PedidosView />}
        {tab === 'clientes' && <ClientesView />}
        {tab === 'reportes' && <ReportesView />}
      </main>
    </div>
  );
}

export default function App() {
  const path = window.location.pathname.replace(/\/+$/, '');
  if (path === '/atacar') {
    return <AtacarView />;
  }
  return <CafeModularApp />;
}
