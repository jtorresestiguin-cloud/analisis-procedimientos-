import { useEffect, useState } from 'react';
import { api, MODO_NAVEGADOR } from './api';
import { BotonBorrar, Selector } from './componentes';
import { fecha } from './formato';
import type { ProcedimientoResumen } from './tipos';

export function Inicio({ abrir }: { abrir: (id: number) => void }) {
  const [lista, setLista] = useState<ProcedimientoResumen[] | null>(null);
  const [q, setQ] = useState('');
  const [nombre, setNombre] = useState('');
  const [plantilla, setPlantilla] = useState<'basica' | 'ejemplo'>('basica');
  const [error, setError] = useState<string | null>(null);

  const cargar = (texto = q) => api.listar(texto).then(setLista).catch(e => setError(e.message));
  useEffect(() => { const t = setTimeout(() => cargar(q), 250); return () => clearTimeout(t); }, [q]); // eslint-disable-line react-hooks/exhaustive-deps

  const crear = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!nombre.trim()) return;
    try { const p = await api.crear(nombre.trim(), plantilla); abrir(p.id); }
    catch (err) { setError((err as Error).message); }
  };

  return (
    <section className="view">
      <div className="head"><div><h1>Procedimientos</h1><p>Elige el procedimiento que quieres analizar o crea uno nuevo. Trabajarás con uno cada vez.</p></div></div>
      {error && <div className="banner bad" role="alert">{error}</div>}
      <div className="grid2 inicio">
        <form className="panel" onSubmit={crear}>
          <h2>Nuevo procedimiento</h2>
          <p>Empieza con las fases habituales y ajústalas después.</p>
          <div className="form" style={{ marginTop: 14, gridTemplateColumns: '1fr' }}>
            <label className="f"><span>Nombre</span><input className="inp" id="nuevo-nombre" value={nombre} onChange={e => setNombre(e.target.value)} placeholder="Por ejemplo: Licencia de obra menor" maxLength={300} /></label>
            <label className="f"><span>Punto de partida</span>
              <Selector valor={plantilla} onCambio={setPlantilla} opciones={[['basica', 'Fases habituales del procedimiento común'], ['ejemplo', 'Caso de ejemplo: ayudas al alquiler']]} /></label>
          </div>
          <button className="btn primary" style={{ marginTop: 16 }} disabled={!nombre.trim()}>Crear y configurar</button>
        </form>
        <div className="panel">
          <div className="panel-head"><div><h2>Guardados</h2></div>
            <input className="inp" style={{ maxWidth: 240 }} type="search" placeholder="Buscar por nombre o código SIA" value={q} onChange={e => setQ(e.target.value)} aria-label="Buscar procedimiento" /></div>
          {lista === null ? <p className="muted">{MODO_NAVEGADOR ? 'Preparando la aplicación. La primera vez tarda unos segundos…' : 'Cargando…'}</p> :
            !lista.length ? <p className="vacio">{q ? 'Ningún procedimiento coincide con la búsqueda.' : 'Todavía no hay procedimientos. Crea el primero con el formulario.'}</p> :
              <ul className="lista-proc">
                {lista.map(p => (
                  <li key={p.id}>
                    <button className="abrir" onClick={() => abrir(p.id)}>
                      <b>{p.nombre}</b>
                      <span className="small muted">{[p.organo, p.sia && `SIA ${p.sia}`, `${p.fases_activas} fases`, `modificado el ${fecha(p.actualizado)}`].filter(Boolean).join(' · ')}</span>
                    </button>
                    <span className="acciones">
                      <button className="btn ghost" onClick={async () => { await api.duplicar(p.id); cargar(); }}>Duplicar</button>
                      <BotonBorrar etiqueta="Borrar" onBorrar={async () => { await api.borrar(p.id); cargar(); }} />
                    </span>
                  </li>
                ))}
              </ul>}
        </div>
      </div>
    </section>
  );
}
