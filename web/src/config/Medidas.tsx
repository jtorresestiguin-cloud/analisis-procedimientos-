import { BotonBorrar, Campo, Chip, Num, PanelCabecera, Selector, Texto } from '../componentes';
import { nuevoId } from '../formato';
import type { Catalogo, Medida } from '../tipos';
import type { Editor } from '../useProcedimiento';

const PARAM: Record<Medida['parametro'], string> = { minutos: 'Minutos de trabajo', subsanacion: '% de subsanación', espera: 'Días de espera' };

export function Medidas({ ed, catalogo }: { ed: Editor; catalogo: Catalogo | null }) {
  const c = ed.config!;
  const fases = c.fases.map(f => [f.id, f.nombre + (f.activa ? '' : ' (inactiva)')] as [string, string]);
  const sugeridas = (catalogo?.medidas ?? []).filter(m => !c.medidas.some(x => x.id === m.id) && c.fases.some(f => f.id === m.fase));
  return (
    <>
      <PanelCabecera titulo="Medidas" texto="Catálogo de medidas de automatización y de simplificación que podrás probar en la simulación: a qué fase afectan, cómo y cuánto cuestan.">
        <button className="btn" onClick={() => ed.editar(cfg => {
          cfg.medidas.push({ id: nuevoId('medida', cfg.medidas.map(m => m.id)), tipo: 'automatizacion', nombre: 'Nueva medida', descripcion: '',
            fase: (cfg.fases.find(f => f.activa) ?? cfg.fases[0]).id, parametro: 'minutos', modo: 'porcentaje', valor: 20, inversion: 0, mantenimiento: 0, ahorro_cargas: 0 });
        })}>+ Añadir medida</button>
      </PanelCabecera>
      {sugeridas.length > 0 && (
        <div className="sugerencias">
          <span className="small muted">Del catálogo:</span>
          {sugeridas.map(m => <button key={m.id} className="btn ghost small" onClick={() => ed.editar(cfg => { cfg.medidas.push(structuredClone({ ...m, ahorro_cargas: m.ahorro_cargas ?? 0, descripcion: m.descripcion ?? '' })); })}>+ {m.nombre}</button>)}
        </div>
      )}
      {!c.medidas.length && <p className="vacio">No hay medidas. Añade una o elige del catálogo.</p>}
      {c.medidas.map((m, i) => {
        const set = <K extends keyof Medida>(k: K, v: Medida[K]) => ed.editar(cfg => { cfg.medidas[i][k] = v; });
        const err = (k: string) => ed.error(`medidas.${i}.${k}`);
        const errMedida = ed.errores.find(e => e.campo === `config.medidas.${i}`)?.mensaje
          ?? ed.errores.find(e => e.campo === 'config' && e.mensaje.includes(`«${m.nombre}»`))?.mensaje;
        return (
          <div className="measure" key={m.id}>
            <Chip tono={m.tipo === 'automatizacion' ? 'info' : 'ok'} punto={false}>{m.tipo === 'automatizacion' ? 'Automatización' : 'Simplificación'}</Chip>
            <div style={{ minWidth: 0 }}>
              <div className="fila-acciones">
                <Texto valor={m.nombre} aria-label="Nombre de la medida" style={{ fontWeight: 600, flex: 1 }} onCambio={v => set('nombre', v)} />
                <BotonBorrar onBorrar={() => ed.editar(cfg => { cfg.medidas.splice(i, 1); })} />
              </div>
              <Texto valor={m.descripcion} aria-label="Descripción" placeholder="Descripción breve (opcional)" style={{ marginTop: 6 }} onCambio={v => set('descripcion', v)} />
              <div className="fields">
                <Campo etiqueta="Tipo"><Selector valor={m.tipo} opciones={[['automatizacion', 'Automatización'], ['simplificacion', 'Simplificación']]} onCambio={v => set('tipo', v)} /></Campo>
                <Campo etiqueta="Fase"><Selector valor={m.fase} opciones={fases} onCambio={v => set('fase', v)} /></Campo>
                <Campo etiqueta="Efecto sobre"><Selector valor={m.parametro} opciones={Object.entries(PARAM) as [Medida['parametro'], string][]} onCambio={v => set('parametro', v)} /></Campo>
                <Campo etiqueta="Cómo"><Selector valor={m.modo} opciones={[['porcentaje', 'Reduce un %'], ['valor', 'Nuevo valor']]} onCambio={v => set('modo', v)} /></Campo>
                <Campo etiqueta={m.modo === 'porcentaje' ? 'Reducción (%)' : `Nuevo valor (${m.parametro === 'minutos' ? 'min' : m.parametro === 'espera' ? 'días' : '%'})`} error={err('valor')}><Num valor={m.valor} min={0} onCambio={v => set('valor', v)} /></Campo>
                <Campo etiqueta="Inversión (€)" error={err('inversion')}><Num valor={m.inversion} min={0} decimales={0} onCambio={v => set('inversion', v)} /></Campo>
                <Campo etiqueta="Mantenimiento anual (€)" error={err('mantenimiento')}><Num valor={m.mantenimiento} min={0} decimales={0} onCambio={v => set('mantenimiento', v)} /></Campo>
                <Campo etiqueta="Ahorro por solicitante (€)" error={err('ahorro_cargas')} ayuda="Menos cargas administrativas"><Num valor={m.ahorro_cargas} min={0} onCambio={v => set('ahorro_cargas', v)} /></Campo>
              </div>
              {errMedida && <p className="err" style={{ marginTop: 8 }}>{errMedida}</p>}
            </div>
          </div>
        );
      })}
    </>
  );
}
