import { useEffect, useState } from 'react';
import { MODO_NAVEGADOR } from './api';
import { Configuracion } from './config/Configuracion';
import { Inicio } from './Inicio';
import { Pendiente } from './Pendiente';
import { useProcedimiento, type EstadoGuardado } from './useProcedimiento';

const PASOS = [['procedimiento', 'Procedimiento'], ['datos', 'Datos'], ['diagnostico', 'Diagnóstico'], ['simulacion', 'Simulación']] as const;
type Paso = (typeof PASOS)[number][0];

function leerRuta(): { id: number | null; paso: Paso } {
  const m = location.hash.match(/^#\/p\/(\d+)(?:\/(\w+))?/);
  const paso = (PASOS.find(([k]) => k === m?.[2])?.[0] ?? 'procedimiento') as Paso;
  return { id: m ? Number(m[1]) : null, paso };
}

export function App() {
  const [ruta, setRuta] = useState(leerRuta);
  useEffect(() => {
    const f = () => { setRuta(leerRuta()); window.scrollTo(0, 0); };
    window.addEventListener('hashchange', f);
    return () => window.removeEventListener('hashchange', f);
  }, []);
  if (ruta.id == null) return <><Cabecera /><main className="wrap"><Inicio abrir={id => { location.hash = `#/p/${id}/procedimiento`; }} /></main></>;
  return <Sesion key={ruta.id} id={ruta.id} paso={ruta.paso} />;
}

function Logo() {
  return (
    <svg className="logo" viewBox="0 0 26 26" aria-hidden="true">
      <rect x="1" y="1" width="24" height="24" rx="6" fill="var(--accent)" />
      <path d="M7 9h12M7 13h8M7 17h5" stroke="var(--accent-ink)" strokeWidth="2" strokeLinecap="round" />
      <circle cx="18" cy="17" r="2.2" fill="var(--accent-ink)" />
    </svg>
  );
}

function Cabecera({ nombre, estado, pasos }: { nombre?: string; estado?: React.ReactNode; pasos?: React.ReactNode }) {
  return (
    <header className="top">
      <div className="wrap">
        <div className="brand">
          <a href="#/" className="brand-link"><Logo /><span className="name">Análisis de procedimientos</span></a>
          {nombre && <span className="proc">{nombre}</span>}
          {estado}
        </div>
        {pasos}
      </div>
      {MODO_NAVEGADOR && <div className="aviso-demo"><div className="wrap">Versión de demostración: los procedimientos se guardan solo en este navegador.</div></div>}
    </header>
  );
}

function IndicadorGuardado({ e, recargar, reintentar }: { e: EstadoGuardado; recargar: () => void; reintentar: () => void }) {
  switch (e.tipo) {
    case 'guardado': return <span className="guardado ok">Guardado</span>;
    case 'pendiente': case 'guardando': return <span className="guardado">Guardando…</span>;
    case 'invalido': return <span className="guardado bad">Sin guardar: revisa los campos marcados</span>;
    case 'conflicto': return <span className="guardado bad">{e.mensaje} <button className="btn ghost" onClick={recargar}>Recargar</button></span>;
    case 'error': return <span className="guardado bad">{e.mensaje} <button className="btn ghost" onClick={reintentar}>Reintentar</button></span>;
  }
}

function Sesion({ id, paso }: { id: number; paso: Paso }) {
  const ed = useProcedimiento(id);
  const sinGuardar = ['pendiente', 'guardando', 'invalido'].includes(ed.estado.tipo);
  useEffect(() => {
    if (!sinGuardar) return;
    const f = (ev: BeforeUnloadEvent) => { ev.preventDefault(); ev.returnValue = ''; };
    window.addEventListener('beforeunload', f);
    return () => window.removeEventListener('beforeunload', f);
  }, [sinGuardar]);

  const pasos = (
    <ol className="steps">
      {PASOS.map(([k, l], i) => (
        <li key={k}><a href={`#/p/${id}/${k}`} aria-current={k === paso ? 'page' : undefined}><span className="n">{i + 1}</span>{l}</a></li>
      ))}
    </ol>
  );
  return (
    <>
      <Cabecera nombre={ed.config?.general.nombre} pasos={pasos}
        estado={<IndicadorGuardado e={ed.estado} recargar={ed.recargar} reintentar={ed.reintentar} />} />
      <main className="wrap">
        {ed.errorCarga ? (
          <div className="panel vacio-grande"><p>{ed.errorCarga}</p><a className="btn" href="#/">Volver a la lista de procedimientos</a></div>
        ) : !ed.config ? <p className="muted">Cargando…</p>
          : paso === 'procedimiento' ? <Configuracion ed={ed} />
            : <Pendiente paso={paso} irA={() => { location.hash = `#/p/${id}/procedimiento`; }} />}
      </main>
    </>
  );
}
