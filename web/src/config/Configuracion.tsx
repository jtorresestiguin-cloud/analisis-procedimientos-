import { useEffect, useState } from 'react';
import { api } from '../api';
import type { Catalogo } from '../tipos';
import type { Editor } from '../useProcedimiento';
import { Cargas } from './Cargas';
import { Fases } from './Fases';
import { General } from './General';
import { Medidas } from './Medidas';
import { Personal } from './Personal';
import { Reglas } from './Reglas';

const PESTANAS = [
  ['general', 'Datos generales', 'general'], ['fases', 'Fases', 'fases'], ['personal', 'Personal y costes', 'grupos'],
  ['reglas', 'Reglas entre fases', 'reglas'], ['cargas', 'Cargas administrativas', 'cargas'], ['medidas', 'Medidas', 'medidas'],
] as const;
type Pestana = (typeof PESTANAS)[number][0];

export function Configuracion({ ed }: { ed: Editor }) {
  const [tab, setTab] = useState<Pestana>(() => {
    try { return (sessionStorage.getItem('pestana') as Pestana) || 'general'; } catch { return 'general'; }
  });
  const [catalogo, setCatalogo] = useState<Catalogo | null>(null);
  useEffect(() => { api.catalogo().then(setCatalogo).catch(() => undefined); }, []);
  useEffect(() => { try { sessionStorage.setItem('pestana', tab); } catch { /* sin almacenamiento */ } }, [tab]);

  const generales = ed.errores.filter(e => e.campo === 'config').map(e => e.mensaje);
  const conErrores = (prefijo: string) => ed.errores.some(e => e.campo.startsWith(`config.${prefijo}`));
  return (
    <section className="view">
      <div className="head"><div><h1>Procedimiento</h1><p>Describe cómo se tramita: plazos, fases, personal y medidas posibles. Los cambios se guardan solos.</p></div></div>
      {generales.length > 0 && (
        <div className="banner bad" role="alert"><b>Hay datos que no encajan y no se han guardado:</b>
          <ul>{generales.map(m => <li key={m}>{m}</li>)}</ul></div>
      )}
      <div className="cfg">
        <nav role="tablist" aria-label="Apartados de la configuración">
          {PESTANAS.map(([k, l, p]) => (
            <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)}>
              {l}{(conErrores(p) || (k === 'personal' && conErrores('general.jornada'))) && <span className="punto-error" aria-label="con errores" />}
            </button>
          ))}
        </nav>
        <div className="panel">
          {tab === 'general' && <General ed={ed} />}
          {tab === 'fases' && <Fases ed={ed} catalogo={catalogo} />}
          {tab === 'personal' && <Personal ed={ed} />}
          {tab === 'reglas' && <Reglas ed={ed} />}
          {tab === 'cargas' && <Cargas ed={ed} />}
          {tab === 'medidas' && <Medidas ed={ed} catalogo={catalogo} />}
        </div>
      </div>
    </section>
  );
}
