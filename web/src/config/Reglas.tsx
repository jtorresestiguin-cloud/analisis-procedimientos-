import { BotonBorrar, Interruptor, Num, PanelCabecera, Selector, Texto } from '../componentes';
import { nuevoId } from '../formato';
import { ACCIONES, type Accion } from '../tipos';
import type { Editor } from '../useProcedimiento';

export function Reglas({ ed }: { ed: Editor }) {
  const c = ed.config!;
  const fases = c.fases.map(f => [f.id, f.nombre] as [string, string]);
  return (
    <>
      <PanelCabecera titulo="Reglas entre fases" texto="Qué ocurre con una parte de los expedientes al terminar una fase: archivo, desistimiento, volver atrás o exigir otra fase.">
        <button className="btn" onClick={() => ed.editar(cfg => {
          cfg.reglas.push({ id: nuevoId('regla', cfg.reglas.map(r => r.id)), fase: cfg.fases[0].id, condicion: 'Describe la situación', pct: 5, accion: 'archivo', destino: null, activa: true });
        })}>+ Añadir regla</button>
      </PanelCabecera>
      {!c.reglas.length && <p className="vacio">No hay reglas. Añade una si una parte de los expedientes sigue un camino distinto al habitual.</p>}
      <div className="lista-reglas">
        {c.reglas.map((r, i) => {
          const err = ed.errores.find(e => e.campo === `config.reglas.${i}`)?.mensaje;
          return (
            <div key={r.id} className={'regla' + (r.activa ? '' : ' off')}>
              <Interruptor activo={r.activa} etiqueta="Regla activa" onCambio={v => ed.editar(cfg => { cfg.reglas[i].activa = v; })} />
              <div className="regla-cuerpo">
                <div className="frase">
                  <span>Al terminar</span>
                  <Selector valor={r.fase} opciones={fases} etiqueta="Fase de origen" onCambio={v => ed.editar(cfg => { cfg.reglas[i].fase = v; })} />
                  <span>, en el</span>
                  <Num valor={r.pct} min={0} max={100} ancho={64} sufijo="%" etiqueta="Porcentaje de casos" onCambio={v => ed.editar(cfg => { cfg.reglas[i].pct = v; })} />
                  <span>de los casos</span>
                </div>
                <Texto valor={r.condicion} aria-label="Situación" placeholder="Situación que se produce" onCambio={v => ed.editar(cfg => { cfg.reglas[i].condicion = v; })} />
                <div className="frase">
                  <span>Entonces</span>
                  <Selector valor={r.accion} etiqueta="Acción" opciones={Object.entries(ACCIONES).map(([k, v]) => [k as Accion, v.l])}
                    onCambio={v => ed.editar(cfg => { cfg.reglas[i].accion = v; cfg.reglas[i].destino = ACCIONES[v].destino ? (cfg.reglas[i].destino ?? cfg.fases[0].id) : null; })} />
                  {ACCIONES[r.accion].destino && <Selector valor={r.destino ?? ''} etiqueta="Fase de destino" opciones={fases} onCambio={v => ed.editar(cfg => { cfg.reglas[i].destino = v; })} />}
                </div>
                {err && <span className="err">{err}</span>}
              </div>
              <BotonBorrar onBorrar={() => ed.editar(cfg => { cfg.reglas.splice(i, 1); })} />
            </div>
          );
        })}
      </div>
    </>
  );
}
