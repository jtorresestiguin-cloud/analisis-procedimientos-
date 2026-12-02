const TEXTOS = {
  datos: ['Datos', 'Aquí podrás importar los expedientes reales (CSV o Excel), introducirlos a mano o indicar datos agregados. Llega en la próxima entrega.'],
  diagnostico: ['Diagnóstico', 'Indicadores, hallazgos, tiempos por fase y evolución mensual calculados con los datos cargados. Llega en la entrega de datos y diagnóstico.'],
  simulacion: ['Simulación', 'Escenarios «qué pasaría si…» con cambios de personal, demanda y medidas, comparados con la situación actual. Llega con el motor de simulación.'],
} as const;

export function Pendiente({ paso, irA }: { paso: keyof typeof TEXTOS; irA: () => void }) {
  const [t, d] = TEXTOS[paso];
  return (
    <section className="view">
      <div className="head"><div><h1>{t}</h1></div></div>
      <div className="panel vacio-grande">
        <p>{d}</p>
        <button className="btn" onClick={irA}>Volver a la configuración</button>
      </div>
    </section>
  );
}
