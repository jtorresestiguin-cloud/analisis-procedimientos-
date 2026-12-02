import { useEffect, useId, useState, type ReactNode } from 'react';

export function Campo({ etiqueta, error, ayuda, children, ancho }: { etiqueta: ReactNode; error?: string; ayuda?: ReactNode; children: ReactNode; ancho?: 'completo' }) {
  return (
    <label className={'f' + (error ? ' con-error' : '')} style={ancho ? { gridColumn: '1 / -1' } : undefined}>
      <span>{etiqueta}</span>
      {children}
      {error ? <span className="err" role="alert">{error}</span> : ayuda ? <span className="ayuda">{ayuda}</span> : null}
    </label>
  );
}

/** Número con coma decimal. Solo comunica valores válidos; mientras se escribe mantiene el texto. */
export function Num({ valor, onCambio, min, max, decimales = 2, ancho, etiqueta, sufijo }: {
  valor: number; onCambio: (v: number) => void; min?: number; max?: number; decimales?: number; ancho?: number; etiqueta?: string; sufijo?: string;
}) {
  const aTexto = (v: number) => (Number.isFinite(v) ? String(+v.toFixed(decimales)).replace('.', ',') : '');
  const [texto, setTexto] = useState(aTexto(valor));
  const [foco, setFoco] = useState(false);
  useEffect(() => { if (!foco) setTexto(aTexto(valor)); }, [valor, foco]); // eslint-disable-line react-hooks/exhaustive-deps
  const leer = (s: string) => {
    const t = s.trim();
    if (t === '') return null;
    // "1.540" y "1.540,5" usan el punto como separador de miles; "0.5" se entiende como decimal
    const norm = t.includes(',') ? t.replace(/\./g, '').replace(',', '.') : /^-?\d{1,3}(\.\d{3})+$/.test(t) ? t.replace(/\./g, '') : t;
    const n = Number(norm);
    return Number.isFinite(n) ? n : null;
  };
  const n = leer(texto);
  const fuera = n != null && ((min != null && n < min) || (max != null && n > max));
  return (
    <span className="num-in">
      <input className={'inp' + (n == null || fuera ? ' mal' : '')} inputMode="decimal" value={texto} aria-label={etiqueta}
        style={ancho ? { width: ancho } : undefined}
        onFocus={() => setFoco(true)}
        onBlur={() => { setFoco(false); setTexto(aTexto(valor)); }}
        onChange={e => { setTexto(e.target.value); const v = leer(e.target.value); if (v != null) onCambio(v); }} />
      {sufijo && <span className="suf">{sufijo}</span>}
    </span>
  );
}

export function Texto({ valor, onCambio, ...resto }: { valor: string; onCambio: (v: string) => void } & Omit<React.InputHTMLAttributes<HTMLInputElement>, 'value' | 'onChange'>) {
  return <input className="inp" value={valor} onChange={e => onCambio(e.target.value)} {...resto} />;
}

export function Selector<T extends string | number>({ valor, opciones, onCambio, etiqueta }: {
  valor: T; opciones: [T, string][]; onCambio: (v: T) => void; etiqueta?: string;
}) {
  return (
    <select className="inp" value={String(valor)} aria-label={etiqueta}
      onChange={e => { const o = opciones.find(([v]) => String(v) === e.target.value); if (o) onCambio(o[0]); }}>
      {opciones.map(([v, l]) => <option key={String(v)} value={String(v)}>{l}</option>)}
    </select>
  );
}

export function Interruptor({ activo, onCambio, etiqueta, children }: { activo: boolean; onCambio: (v: boolean) => void; etiqueta?: string; children?: ReactNode }) {
  const id = useId();
  const sw = <input id={id} type="checkbox" className="switch" checked={activo} aria-label={children ? undefined : etiqueta}
    onChange={e => onCambio(e.target.checked)} onClick={e => e.stopPropagation()} />;
  if (!children) return sw;
  return <label className="check" htmlFor={id}>{sw}{children}</label>;
}

export function Contador({ valor, onCambio, min = 0, max = 999, etiqueta }: { valor: number; onCambio: (v: number) => void; min?: number; max?: number; etiqueta: string }) {
  return (
    <span className="stepper" role="group" aria-label={etiqueta}>
      <button type="button" onClick={() => onCambio(Math.max(min, valor - 1))} aria-label={`Quitar: ${etiqueta}`} disabled={valor <= min}>−</button>
      <span className="num">{valor}</span>
      <button type="button" onClick={() => onCambio(Math.min(max, valor + 1))} aria-label={`Añadir: ${etiqueta}`} disabled={valor >= max}>+</button>
    </span>
  );
}

export function Chip({ tono, children, punto = true }: { tono: 'ok' | 'warn' | 'bad' | 'info'; children: ReactNode; punto?: boolean }) {
  return <span className={`chip ${tono}${punto ? '' : ' plain'}`}>{children}</span>;
}

/** Botón de borrado con confirmación en el propio lugar (sin diálogos del navegador). */
export function BotonBorrar({ onBorrar, aviso, etiqueta = 'Quitar' }: { onBorrar: () => void; aviso?: string; etiqueta?: string }) {
  const [pide, setPide] = useState(false);
  if (!pide) return <button type="button" className="btn ghost peligro" onClick={() => setPide(true)}>{etiqueta}</button>;
  return (
    <span className="confirma">
      {aviso && <span className="small">{aviso}</span>}
      <button type="button" className="btn peligro-lleno" onClick={() => { setPide(false); onBorrar(); }}>Sí, quitar</button>
      <button type="button" className="btn ghost" onClick={() => setPide(false)}>Cancelar</button>
    </span>
  );
}

export function PanelCabecera({ titulo, texto, children }: { titulo: string; texto?: ReactNode; children?: ReactNode }) {
  return (
    <div className="panel-head">
      <div><h2>{titulo}</h2>{texto && <p>{texto}</p>}</div>
      {children && <div className="acciones">{children}</div>}
    </div>
  );
}
