import type { Catalogo, Config, ErrorCampo, ProcedimientoCompleto, ProcedimientoResumen, Resumen } from './tipos';

export class ErrorApi extends Error {
  constructor(public estado: number, mensaje: string, public errores: ErrorCampo[] = []) { super(mensaje); }
}

async function pedir<T>(metodo: string, ruta: string, cuerpo?: unknown): Promise<T> {
  let r: Response;
  try {
    r = await fetch('/api' + ruta, {
      method: metodo,
      headers: cuerpo === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo),
    });
  } catch {
    throw new ErrorApi(0, 'No hay conexión con el servidor. Comprueba la red e inténtalo de nuevo.');
  }
  if (r.status === 204) return undefined as T;
  const datos = await r.json().catch(() => ({}));
  if (!r.ok) throw new ErrorApi(r.status, datos.detalle ?? datos.detail ?? `Error ${r.status}`, datos.errores ?? []);
  return datos as T;
}

export const api = {
  catalogo: () => pedir<Catalogo>('GET', '/catalogo'),
  listar: (q = '') => pedir<ProcedimientoResumen[]>('GET', '/procedimientos' + (q ? `?q=${encodeURIComponent(q)}` : '')),
  crear: (nombre: string, plantilla: 'basica' | 'ejemplo') => pedir<ProcedimientoCompleto>('POST', '/procedimientos', { nombre, plantilla }),
  leer: (id: number) => pedir<ProcedimientoCompleto>('GET', `/procedimientos/${id}`),
  guardar: (id: number, version: number, config: Config) => pedir<ProcedimientoCompleto>('PUT', `/procedimientos/${id}`, { version, config }),
  duplicar: (id: number) => pedir<ProcedimientoCompleto>('POST', `/procedimientos/${id}/duplicar`),
  borrar: (id: number) => pedir<void>('DELETE', `/procedimientos/${id}`),
  resumen: (id: number) => pedir<Resumen>('GET', `/procedimientos/${id}/resumen`),
};
