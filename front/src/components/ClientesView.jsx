import React, { useEffect, useState } from 'react';

export default function ClientesView() {
  const [clientes, setClientes] = useState([]);
  const [nombre, setNombre] = useState('');
  const [email, setEmail] = useState('');
  const [rol, setRol] = useState('Estudiante');
  const [guardando, setGuardando] = useState(false);

  const cargar = async () => {
    try {
      const resp = await fetch('/api/usuarios', { cache: 'no-store' });
      if (resp.ok) setClientes(await resp.json());
    } catch {
    }
  };

  useEffect(() => {
    cargar();
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!nombre.trim() || !email.trim()) return;
    setGuardando(true);
    try {
      const resp = await fetch('/api/usuarios', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ nombre, email, rol }),
      });
      if (resp.ok) {
        setNombre('');
        setEmail('');
        await cargar();
      }
    } finally {
      setGuardando(false);
    }
  };

  return (
    <section style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
      <div className="view-header" style={{ marginBottom: 0 }}>
        <div>
          <h1 className="view-title">Clientes</h1>
          <p className="view-sub">Registro compartido directamente con el módulo de Tienda.</p>
        </div>
      </div>

      <div className="surface-card surface-pad">
        <form className="form-grid" onSubmit={handleSubmit}>
          <div>
            <label className="field-label" htmlFor="c-nombre">
              Nombre completo
            </label>
            <input
              id="c-nombre"
              className="text-input"
              placeholder="Ej. Valeria Paredes"
              value={nombre}
              onChange={(e) => setNombre(e.target.value)}
              required
            />
          </div>
          <div>
            <label className="field-label" htmlFor="c-email">
              Correo institucional
            </label>
            <input
              id="c-email"
              type="email"
              className="text-input"
              placeholder="valeria@campus.edu"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </div>
          <div>
            <label className="field-label" htmlFor="c-rol">
              Perfil
            </label>
            <select
              id="c-rol"
              className="select-input"
              value={rol}
              onChange={(e) => setRol(e.target.value)}
            >
              <option value="Estudiante">Estudiante</option>
              <option value="Docente">Docente</option>
              <option value="Administrativo">Administrativo</option>
            </select>
          </div>
          <button type="submit" className="btn-primary" disabled={guardando}>
            {guardando ? 'Guardando...' : 'Registrar'}
          </button>
        </form>
      </div>

      <div className="surface-card">
        <table className="data-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Nombre</th>
              <th>Correo</th>
              <th>Perfil</th>
            </tr>
          </thead>
          <tbody>
            {clientes.map((c) => (
              <tr key={c.id}>
                <td className="mono">#{c.id}</td>
                <td>{c.nombre}</td>
                <td className="mono" style={{ color: 'var(--text-secondary)' }}>
                  {c.email}
                </td>
                <td>
                  <span className="badge neutral">{c.rol}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
