export const fmt = (v: number | null | undefined, d = 0) =>
  v == null || !isFinite(v) ? '—' : v.toLocaleString('es-ES', { minimumFractionDigits: d, maximumFractionDigits: d });
export const eur = (v: number | null | undefined, d = 0) => (v == null ? '—' : fmt(v, d) + ' €');
export const fecha = (iso: string) =>
  new Date(iso).toLocaleString('es-ES', { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' });

/** Identificador interno a partir de un texto, único dentro de `usados`. */
export function nuevoId(texto: string, usados: Iterable<string>): string {
  const base = texto.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '')
    .replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 30) || 'elemento';
  const u = new Set(usados);
  let id = base, i = 2;
  while (u.has(id)) id = `${base}-${i++}`;
  return id;
}

export function estado(u: number | null): ['ok' | 'warn' | 'bad', string] {
  if (u == null) return ['bad', 'Sin personal'];
  return u > 1 ? ['bad', 'No da abasto'] : u > 0.85 ? ['warn', 'Ajustada'] : ['ok', 'Holgada'];
}
