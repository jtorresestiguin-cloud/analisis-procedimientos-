import { useState } from 'react';
import { BotonBorrar, Campo, Chip, Num, PanelCabecera, Texto } from '../componentes';
import { estado, eur, fmt } from '../formato';
import type { Editor } from '../useProcedimiento';

export function Personal({ ed }: { ed: Editor }) {
  const c = ed.config!, g = c.general, r = ed.resumen;
  const [nuevo, setNuevo] = useState('');
  const usado = (id: string) => c.fases.some(f => f.personal.some(p => p.grupo === id));
  const idValido = /^[A-Z0-9]{1,6}$/.test(nuevo) && !c.grupos.some(x => x.id === nuevo);
  return (
    <>
      <PanelCabecera titulo="Personal y costes" texto={`Coste anual por persona de cada grupo. El coste por hora divide entre ${fmt(g.horas_anuales)} horas efectivas al año.`} />
      <div className="tscroll"><table>
        <thead><tr><th>Grupo</th><th>Descripción</th><th className="r">Coste anual</th><th className="r">Coste por hora</th><th /></tr></thead>
        <tbody>
          {c.grupos.map((gr, i) => (
            <tr key={gr.id}>
              <td><b>{gr.id}</b></td>
              <td><Texto valor={gr.nombre} onCambio={v => ed.editar(cfg => { cfg.grupos[i].nombre = v; })} aria-label={`Descripción de ${gr.id}`} /></td>
              <td className="r"><Num valor={gr.coste_anual} min={0} decimales={0} ancho={110} sufijo="€" etiqueta={`Coste anual de ${gr.id}`} onCambio={v => ed.editar(cfg => { cfg.grupos[i].coste_anual = v; })} /></td>
              <td className="r">{fmt(gr.coste_anual / g.horas_anuales, 2)} €</td>
              <td className="r">{usado(gr.id) ? <span className="small muted" title="Está asignado a alguna fase">En uso</span> : <BotonBorrar onBorrar={() => ed.editar(cfg => { cfg.grupos.splice(i, 1); })} />}</td>
            </tr>
          ))}
        </tbody>
      </table></div>
      <div className="fila-acciones" style={{ marginTop: 10 }}>
        <input className="inp" style={{ width: 120 }} placeholder="Código (p. ej. B)" value={nuevo} maxLength={6} aria-label="Código del nuevo grupo"
          onChange={e => setNuevo(e.target.value.toUpperCase().replace(/[^A-Z0-9]/g, ''))} />
        <button className="btn" disabled={!idValido} onClick={() => { ed.editar(cfg => { cfg.grupos.push({ id: nuevo, nombre: 'Nuevo grupo', coste_anual: 35000 }); }); setNuevo(''); }}>+ Añadir grupo</button>
      </div>

      <h3 className="sub">Jornada y calendario</h3>
      <div className="form">
        <Campo etiqueta="Minutos de trabajo efectivo al día" error={ed.error('general.jornada_minutos')} ayuda={`${fmt(g.jornada_minutos / 60, 1)} horas`}>
          <Num valor={g.jornada_minutos} min={1} max={1440} decimales={0} onCambio={v => ed.editar(cfg => { cfg.general.jornada_minutos = Math.round(v); })} />
        </Campo>
        <Campo etiqueta="Días hábiles al año" error={ed.error('general.dias_habiles_anuales')}>
          <Num valor={g.dias_habiles_anuales} min={1} max={366} decimales={0} onCambio={v => ed.editar(cfg => { cfg.general.dias_habiles_anuales = Math.round(v); })} />
        </Campo>
        <Campo etiqueta="Horas efectivas al año por persona" error={ed.error('general.horas_anuales')} ayuda="Descontadas vacaciones y permisos">
          <Num valor={g.horas_anuales} min={1} decimales={0} onCambio={v => ed.editar(cfg => { cfg.general.horas_anuales = Math.round(v); })} />
        </Campo>
      </div>

      <h3 className="sub">Capacidad y coste por fase</h3>
      <p className="small muted" style={{ marginBottom: 8 }}>Comprobación rápida con la entrada media. El diagnóstico tendrá en cuenta los picos, las colas y los datos reales.</p>
      {r && <div className="tscroll"><table>
        <thead><tr><th>Fase</th><th className="r">Personas</th><th className="r">Puede tramitar</th><th className="r">Le llegan</th><th>Estado</th><th className="r">Coste imputado</th></tr></thead>
        <tbody>{r.fases.map(f => { const [t, l] = estado(f.utilizacion); return (
          <tr key={f.id}><td>{f.nombre}</td><td className="r">{f.personas}</td><td className="r">{fmt(f.capacidad_diaria, 1)}/día</td><td className="r">{fmt(f.carga_diaria, 1)}/día</td><td><Chip tono={t}>{l}</Chip></td><td className="r">{eur(f.coste_imputado)}</td></tr>); })}
        </tbody>
        <tfoot><tr><td colSpan={5}>Total al año · {eur(r.coste_por_expediente, 2)} por expediente</td><td className="r">{eur(r.coste_personal_anual)}</td></tr></tfoot>
      </table></div>}
    </>
  );
}
