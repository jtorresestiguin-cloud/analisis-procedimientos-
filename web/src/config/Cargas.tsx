import { BotonBorrar, Num, PanelCabecera, Selector, Texto } from '../componentes';
import { eur, fmt, nuevoId } from '../formato';
import type { Editor } from '../useProcedimiento';

export function Cargas({ ed }: { ed: Editor }) {
  const c = ed.config!, r = ed.resumen;
  const tipos = c.tipos_carga.map(t => [t.n, `${t.n}. ${t.descripcion}`] as [number, string]);
  const coste = (n: number) => c.tipos_carga.find(t => t.n === n)?.coste_unitario ?? 0;
  const total = c.cargas.reduce((a, d) => a + coste(d.tipo) * d.cantidad, 0);
  return (
    <>
      <PanelCabecera titulo="Cargas administrativas" texto="Lo que cuesta a quien solicita cumplir con el procedimiento, según el Método de Costes Estándar del Manual de simplificación administrativa.">
        <button className="btn" onClick={() => ed.editar(cfg => {
          cfg.cargas.push({ id: nuevoId('documento', cfg.cargas.map(d => d.id)), documento: 'Nuevo documento', fase: cfg.fases[0].id, tipo: 7, cantidad: 1 });
        })}>+ Añadir documento</button>
      </PanelCabecera>
      <div className="tscroll"><table>
        <thead><tr><th>Documento u obligación</th><th>Fase</th><th>Tipo de carga (tabla A)</th><th className="r">Cantidad media</th><th className="r">Por expediente</th><th /></tr></thead>
        <tbody>
          {c.cargas.map((d, i) => (
            <tr key={d.id}>
              <td style={{ minWidth: 200 }}><Texto valor={d.documento} aria-label="Documento" onCambio={v => ed.editar(cfg => { cfg.cargas[i].documento = v; })} /></td>
              <td><Selector valor={d.fase} etiqueta="Fase" opciones={c.fases.map(f => [f.id, f.nombre] as [string, string])} onCambio={v => ed.editar(cfg => { cfg.cargas[i].fase = v; })} /></td>
              <td><Selector valor={d.tipo} etiqueta="Tipo de carga" opciones={tipos} onCambio={v => ed.editar(cfg => { cfg.cargas[i].tipo = v; })} /></td>
              <td className="r"><Num valor={d.cantidad} min={0} ancho={72} etiqueta="Cantidad media" onCambio={v => ed.editar(cfg => { cfg.cargas[i].cantidad = v; })} /></td>
              <td className="r">{fmt(coste(d.tipo) * d.cantidad, 2)} €</td>
              <td className="r"><BotonBorrar onBorrar={() => ed.editar(cfg => { cfg.cargas.splice(i, 1); })} /></td>
            </tr>
          ))}
        </tbody>
        <tfoot><tr><td colSpan={4}>Total por expediente · al año: {eur(r?.cargas.anual ?? total * c.general.solicitudes_anuales)}</td><td className="r">{fmt(total, 2)} €</td><td /></tr></tfoot>
      </table></div>
      <p className="small muted" style={{ marginTop: 8 }}>Cantidad media por expediente: 0,3 significa que lo presenta el 30 % de los solicitantes.</p>

      <details className="plegable">
        <summary>Costes unitarios de la tabla A</summary>
        <div className="tscroll"><table>
          <thead><tr><th>N.º</th><th>Tipo de carga</th><th className="r">Coste unitario</th></tr></thead>
          <tbody>{c.tipos_carga.map((t, i) => (
            <tr key={t.n}><td>{t.n}</td><td>{t.descripcion}</td>
              <td className="r"><Num valor={t.coste_unitario} min={0} ancho={90} sufijo="€" etiqueta={`Coste de ${t.descripcion}`} onCambio={v => ed.editar(cfg => { cfg.tipos_carga[i].coste_unitario = v; })} /></td></tr>
          ))}</tbody>
        </table></div>
      </details>
    </>
  );
}
