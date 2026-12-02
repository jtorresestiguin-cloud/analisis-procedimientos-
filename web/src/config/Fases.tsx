import { useState } from 'react';
import { BotonBorrar, Campo, Chip, Contador, Interruptor, Num, PanelCabecera, Selector, Texto } from '../componentes';
import { estado, nuevoId } from '../formato';
import { ETAPAS, type Catalogo, type Config, type Fase } from '../tipos';
import type { Editor } from '../useProcedimiento';

function dependientes(c: Config, id: string) {
  const r = c.reglas.filter(x => x.fase === id || x.destino === id).length;
  const m = c.medidas.filter(x => x.fase === id).length;
  const d = c.cargas.filter(x => x.fase === id).length;
  const partes = [m && `${m} ${m === 1 ? 'medida' : 'medidas'}`, r && `${r} ${r === 1 ? 'regla' : 'reglas'}`, d && `${d} ${d === 1 ? 'documento' : 'documentos'}`].filter(Boolean);
  return partes.length ? `También se quitarán ${partes.join(', ')}.` : undefined;
}

export function Fases({ ed, catalogo }: { ed: Editor; catalogo: Catalogo | null }) {
  const c = ed.config!;
  const [abierta, setAbierta] = useState<string | null>(null);
  const [nueva, setNueva] = useState('');
  const disponibles = (catalogo?.fases ?? []).filter(f => !c.fases.some(x => x.id === f.id));

  const anadir = () => {
    if (!nueva) return;
    ed.editar(cfg => {
      let f: Fase;
      if (nueva === '__nueva') {
        f = { id: nuevoId('fase', cfg.fases.map(x => x.id)), nombre: 'Nueva fase', etapa: 'Instrucción', base_legal: '', activa: true,
          minutos: 15, personal: [{ grupo: cfg.grupos.find(g => g.id === 'A2')?.id ?? cfg.grupos[0].id, personas: 1 }], dedicacion: 50, espera: 0, pct_aplica: 100,
          subsanacion: null, pendientes_iniciales: 0 };
      } else {
        const b = catalogo!.fases.find(x => x.id === nueva)!;
        f = { base_legal: '', activa: true, minutos: 10, personal: [], dedicacion: 100, espera: 0, pct_aplica: 100,
          subsanacion: null, pendientes_iniciales: 0, ...structuredClone(b) } as Fase;
        f.activa = true;
        f.personal = f.personal.filter(p => cfg.grupos.some(g => g.id === p.grupo));
      }
      // Se inserta tras la última fase de su etapa para respetar el orden de tramitación
      const iUlt = cfg.fases.map(x => ETAPAS.indexOf(x.etapa) <= ETAPAS.indexOf(f.etapa)).lastIndexOf(true);
      cfg.fases.splice(iUlt + 1, 0, f);
      setAbierta(f.id);
    });
    setNueva('');
  };

  const mover = (id: string, dir: -1 | 1) => ed.editar(cfg => {
    const i = cfg.fases.findIndex(f => f.id === id);
    let j = i + dir;
    while (j >= 0 && j < cfg.fases.length && cfg.fases[j].etapa !== cfg.fases[i].etapa) j += dir;
    if (j < 0 || j >= cfg.fases.length) return;
    [cfg.fases[i], cfg.fases[j]] = [cfg.fases[j], cfg.fases[i]];
  });

  const quitar = (id: string) => ed.editar(cfg => {
    cfg.fases = cfg.fases.filter(f => f.id !== id);
    cfg.reglas = cfg.reglas.filter(r => r.fase !== id && r.destino !== id);
    cfg.medidas = cfg.medidas.filter(m => m.fase !== id);
    cfg.cargas = cfg.cargas.filter(d => d.fase !== id);
  });

  return (
    <>
      <PanelCabecera titulo="Fases" texto="Activa las fases que tiene el procedimiento, en el orden en que se tramitan. Despliega una fase para ajustar tiempos, personal y esperas.">
        <Selector valor={nueva} onCambio={setNueva} etiqueta="Fase que añadir"
          opciones={[['', 'Añadir una fase…'], ...disponibles.map(f => [f.id, f.nombre] as [string, string]), ['__nueva', 'Fase personalizada']]} />
        <button className="btn" onClick={anadir} disabled={!nueva}>Añadir</button>
      </PanelCabecera>
      {ETAPAS.map(et => {
        const fs = c.fases.map((f, i) => ({ f, i })).filter(x => x.f.etapa === et);
        if (!fs.length) return null;
        return (
          <div key={et}>
            <div className="etapa-h">{et}</div>
            {fs.map(({ f, i }, k) => {
              const r = ed.resumen?.fases.find(x => x.id === f.id);
              const [tono, txt] = estado(r?.utilizacion ?? null);
              const err = (k2: string) => ed.error(`fases.${i}.${k2}`);
              const conError = ed.errores.some(e => e.campo.startsWith(`config.fases.${i}.`));
              return (
                <details key={f.id} className={'phase' + (f.activa ? '' : ' off') + (conError ? ' con-error' : '')} open={abierta === f.id}
                  onToggle={e => { const o = (e.target as HTMLDetailsElement).open; setAbierta(o ? f.id : abierta === f.id ? null : abierta); }}>
                  <summary>
                    <Interruptor activo={f.activa} etiqueta={`Fase activa: ${f.nombre}`} onCambio={v => ed.editar(cfg => { cfg.fases[i].activa = v; })} />
                    <span className="nm"><b>{f.nombre}</b><br /><span className="mono">{f.base_legal || 'Sin base legal indicada'}</span></span>
                    <span className="meta num">{f.minutos} min · {f.personal.map(p => `${p.personas}×${p.grupo}`).join(' · ') || 'sin personal'}{f.espera ? ` · espera ${f.espera} d` : ''}</span>
                    {f.activa && r ? <Chip tono={tono}>{txt}</Chip> : <span />}
                    <span className="caret" aria-hidden="true">›</span>
                  </summary>
                  <div className="body">
                    <div className="form">
                      <Campo etiqueta="Nombre" error={err('nombre')}><Texto valor={f.nombre} onCambio={v => ed.editar(cfg => { cfg.fases[i].nombre = v; })} /></Campo>
                      <Campo etiqueta="Etapa"><Selector valor={f.etapa} opciones={ETAPAS.map(e => [e, e] as [typeof e, string])} onCambio={v => ed.editar(cfg => { cfg.fases[i].etapa = v; })} /></Campo>
                      <Campo etiqueta="Base legal"><Texto valor={f.base_legal} onCambio={v => ed.editar(cfg => { cfg.fases[i].base_legal = v; })} /></Campo>
                      <Campo etiqueta="Minutos de trabajo por expediente" error={err('minutos')}><Num valor={f.minutos} min={0} onCambio={v => ed.editar(cfg => { cfg.fases[i].minutos = v; })} /></Campo>
                      <Campo etiqueta="Dedicación al procedimiento (%)" error={err('dedicacion')} ayuda="Parte de la jornada del personal asignado"><Num valor={f.dedicacion} min={0} max={100} onCambio={v => ed.editar(cfg => { cfg.fases[i].dedicacion = v; })} /></Campo>
                      <Campo etiqueta="Espera ajena a la unidad (días hábiles)" error={err('espera')} ayuda="Informes de otros órganos, sesiones, comparecencia…"><Num valor={f.espera} min={0} onCambio={v => ed.editar(cfg => { cfg.fases[i].espera = v; })} /></Campo>
                      <Campo etiqueta="Expedientes que pasan por la fase (%)" error={err('pct_aplica')}><Num valor={f.pct_aplica} min={0} max={100} onCambio={v => ed.editar(cfg => { cfg.fases[i].pct_aplica = v; })} /></Campo>
                      <Campo etiqueta="Pendientes al empezar" error={err('pendientes_iniciales')} ayuda="Expedientes ya acumulados en la fase"><Num valor={f.pendientes_iniciales} min={0} decimales={0} onCambio={v => ed.editar(cfg => { cfg.fases[i].pendientes_iniciales = Math.round(v); })} /></Campo>
                    </div>
                    <div>
                      <Interruptor activo={!!f.subsanacion} onCambio={v => ed.editar(cfg => { cfg.fases[i].subsanacion = v ? { pct: 20, plazo: 10 } : null; })}>
                        Esta fase puede requerir subsanación <span className="mono">art. 68 LPAC</span>
                      </Interruptor>
                      {f.subsanacion && (
                        <div className="form" style={{ marginTop: 12 }}>
                          <Campo etiqueta="Solicitudes que hay que subsanar (%)" error={err('subsanacion.pct')}><Num valor={f.subsanacion.pct} min={0} max={100} onCambio={v => ed.editar(cfg => { cfg.fases[i].subsanacion!.pct = v; })} /></Campo>
                          <Campo etiqueta="Plazo para subsanar (días hábiles)" error={err('subsanacion.plazo')}><Num valor={f.subsanacion.plazo} min={0} onCambio={v => ed.editar(cfg => { cfg.fases[i].subsanacion!.plazo = v; })} /></Campo>
                        </div>
                      )}
                    </div>
                    <div>
                      <div className="small muted" style={{ marginBottom: 6, fontWeight: 500 }}>Personal asignado</div>
                      <div className="staff">
                        {f.personal.map((p, j) => (
                          <span className="pill" key={j}>
                            <Selector valor={p.grupo} etiqueta="Grupo" opciones={c.grupos.map(g => [g.id, g.id] as [string, string])} onCambio={v => ed.editar(cfg => { cfg.fases[i].personal[j].grupo = v; })} />
                            <Contador valor={p.personas} etiqueta={`personas ${p.grupo}`} onCambio={v => ed.editar(cfg => { cfg.fases[i].personal[j].personas = v; })} />
                            <button className="x" aria-label={`Quitar ${p.grupo}`} onClick={() => ed.editar(cfg => { cfg.fases[i].personal.splice(j, 1); })}>×</button>
                          </span>
                        ))}
                        <button className="btn ghost small" onClick={() => ed.editar(cfg => { cfg.fases[i].personal.push({ grupo: cfg.grupos.find(g => !f.personal.some(p => p.grupo === g.id))?.id ?? cfg.grupos[0].id, personas: 1 }); })}>+ Otro grupo</button>
                      </div>
                    </div>
                    <div className="fila-acciones">
                      <button className="btn ghost" onClick={() => mover(f.id, -1)} disabled={k === 0}>↑ Subir</button>
                      <button className="btn ghost" onClick={() => mover(f.id, 1)} disabled={k === fs.length - 1}>↓ Bajar</button>
                      <span style={{ flex: 1 }} />
                      <BotonBorrar etiqueta="Quitar la fase" aviso={dependientes(c, f.id)} onBorrar={() => quitar(f.id)} />
                    </div>
                  </div>
                </details>
              );
            })}
          </div>
        );
      })}
    </>
  );
}
