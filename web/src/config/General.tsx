import { Campo, Interruptor, Num, PanelCabecera, Selector, Texto } from '../componentes';
import { fmt } from '../formato';
import type { Editor } from '../useProcedimiento';

const MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];

export function General({ ed }: { ed: Editor }) {
  const g = ed.config!.general;
  const set = <K extends keyof typeof g>(k: K, v: (typeof g)[K]) => ed.editar(c => { c.general[k] = v; });
  const total = g.perfil_mensual.reduce((a, b) => a + b, 0) || 1;
  const porMes = g.perfil_mensual.map(p => g.solicitudes_anuales * p / total);
  const maxMes = Math.max(...porMes, 1);
  return (
    <>
      <PanelCabecera titulo="Datos generales" texto="Identificación del procedimiento, régimen de plazos y volumen de solicitudes." />
      <div className="form">
        <Campo etiqueta="Nombre del procedimiento" error={ed.error('general.nombre')} ancho="completo">
          <Texto valor={g.nombre} onCambio={v => set('nombre', v)} maxLength={300} />
        </Campo>
        <Campo etiqueta="Órgano competente" error={ed.error('general.organo')}>
          <Texto valor={g.organo} onCambio={v => set('organo', v)} />
        </Campo>
        <Campo etiqueta="Código SIA" error={ed.error('general.sia')} ayuda="Solo números">
          <Texto valor={g.sia} onCambio={v => set('sia', v)} inputMode="numeric" maxLength={9} />
        </Campo>
        <Campo etiqueta="Plazo máximo para resolver y notificar" error={ed.error('general.plazo')} ayuda={ed.resumen ? `Equivale a ${ed.resumen.plazo_dias_habiles} días hábiles` : 'Art. 21 LPAC'}>
          <Num valor={g.plazo} onCambio={v => set('plazo', Math.round(v))} min={1} decimales={0} />
        </Campo>
        <Campo etiqueta="Unidad del plazo">
          <Selector valor={g.unidad_plazo} onCambio={v => set('unidad_plazo', v)} opciones={[['meses', 'Meses'], ['habiles', 'Días hábiles'], ['naturales', 'Días naturales']]} />
        </Campo>
        <Campo etiqueta="El plazo se computa desde">
          <Selector valor={g.computo} onCambio={v => set('computo', v)} opciones={[['solicitud', 'La entrada de la solicitud'], ['oficio', 'El acuerdo de inicio (de oficio)']]} />
        </Campo>
        <Campo etiqueta="Sentido del silencio" ayuda="Arts. 24 y 25 LPAC">
          <Selector valor={g.silencio} onCambio={v => set('silencio', v)} opciones={[['desestimatorio', 'Desestimatorio'], ['estimatorio', 'Estimatorio']]} />
        </Campo>
      </div>
      <div style={{ marginTop: 18 }}>
        <Interruptor activo={g.suspender_subsanacion} onCambio={v => set('suspender_subsanacion', v)}>
          Suspender el plazo durante la subsanación <span className="mono">art. 22.1.a LPAC</span>
        </Interruptor>
      </div>

      <h3 className="sub">Solicitudes</h3>
      <div className="form">
        <Campo etiqueta="Solicitudes al año" error={ed.error('general.solicitudes_anuales')} ayuda={ed.resumen ? `${fmt(ed.resumen.entrada_diaria_media, 1)} al día hábil de media` : undefined}>
          <Num valor={g.solicitudes_anuales} onCambio={v => set('solicitudes_anuales', Math.round(v))} min={0} decimales={0} />
        </Campo>
      </div>
      <p className="small muted" style={{ margin: '14px 0 8px' }}>Reparto a lo largo del año: peso relativo de cada mes (1 = un mes normal). {ed.error('general.perfil_mensual') && <span className="err">{ed.error('general.perfil_mensual')}</span>}</p>
      <div className="meses">
        {MESES.map((m, i) => (
          <div key={m} className="mes">
            <div className="mes-barra" title={`${fmt(porMes[i])} solicitudes`}><i style={{ height: `${porMes[i] / maxMes * 100}%` }} /></div>
            <span className="num small">{fmt(porMes[i])}</span>
            <Num valor={g.perfil_mensual[i]} min={0} decimales={2} etiqueta={`Peso de ${m}`}
              onCambio={v => ed.editar(c => { c.general.perfil_mensual[i] = Math.max(0, v); })} />
            <span className="small muted">{m}</span>
          </div>
        ))}
      </div>
    </>
  );
}
