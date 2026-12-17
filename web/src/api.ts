import type { Catalogo, Config, ErrorCampo, ProcedimientoCompleto, ProcedimientoResumen, Resumen } from './tipos';

export class ErrorApi extends Error {
  constructor(public estado: number, mensaje: string, public errores: ErrorCampo[] = []) { super(mensaje); }
}

/** En la versión publicada en GitHub Pages no hay servidor: la API se ejecuta en el navegador. */
export const MODO_NAVEGADOR = import.meta.env.VITE_MODO === 'navegador';

async function llamar(metodo: string, ruta: string, cuerpo?: unknown): Promise<{ estado: number; datos: any }> {
  if (MODO_NAVEGADOR) {
    try {
      const { atenderEnNavegador } = await import('./navegador/motor');
      const r = await atenderEnNavegador(metodo, ruta, cuerpo);
      return { estado: r.estado, datos: r.cuerpo ?? {} };
    } catch (e) {
      console.error(e);
      throw new ErrorApi(0, 'No se ha podido preparar la aplicación en el navegador. Comprueba la conexión y recarga la página.');
    }
  }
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
  return { estado: r.status, datos: r.status === 204 ? {} : await r.json().catch(() => ({})) };
}

async function pedir<T>(metodo: string, ruta: string, cuerpo?: unknown): Promise<T> {
  const { estado, datos } = await llamar(metodo, ruta, cuerpo);
  if (estado === 204) return undefined as T;
  if (estado >= 400) throw new ErrorApi(estado, datos.detalle ?? datos.detail ?? `Error ${estado}`, datos.errores ?? []);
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
