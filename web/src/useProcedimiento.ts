import { useCallback, useEffect, useRef, useState } from 'react';
import { api, ErrorApi } from './api';
import type { Config, ErrorCampo, Resumen } from './tipos';

export type EstadoGuardado =
  | { tipo: 'guardado'; cuando?: Date }
  | { tipo: 'pendiente' }
  | { tipo: 'guardando' }
  | { tipo: 'invalido' }
  | { tipo: 'conflicto'; mensaje: string }
  | { tipo: 'error'; mensaje: string };

const ESPERA_MS = 700;

/** Carga un procedimiento y guarda automáticamente cada cambio, con control de versión. */
export function useProcedimiento(id: number) {
  const [config, setConfig] = useState<Config | null>(null);
  const [resumen, setResumen] = useState<Resumen | null>(null);
  const [errores, setErrores] = useState<ErrorCampo[]>([]);
  const [estado, setEstado] = useState<EstadoGuardado>({ tipo: 'guardado' });
  const [errorCarga, setErrorCarga] = useState<string | null>(null);

  const version = useRef(0);
  const ultima = useRef<Config | null>(null);     // última configuración editada
  const enCurso = useRef(false);
  const repetir = useRef(false);
  const temporizador = useRef<number>();

  const cargar = useCallback(async () => {
    setErrorCarga(null);
    try {
      const p = await api.leer(id);
      version.current = p.version;
      ultima.current = p.config;
      setConfig(p.config);
      setErrores([]);
      setEstado({ tipo: 'guardado' });
      setResumen(await api.resumen(id));
    } catch (e) {
      setErrorCarga((e as Error).message);
    }
  }, [id]);

  useEffect(() => { cargar(); return () => window.clearTimeout(temporizador.current); }, [cargar]);

  const guardar = useCallback(async () => {
    if (!ultima.current) return;
    if (enCurso.current) { repetir.current = true; return; }
    enCurso.current = true;
    const enviada = ultima.current;
    setEstado({ tipo: 'guardando' });
    try {
      const p = await api.guardar(id, version.current, enviada);
      version.current = p.version;
      setErrores([]);
      if (ultima.current === enviada) {
        setEstado({ tipo: 'guardado', cuando: new Date() });
        api.resumen(id).then(setResumen).catch(() => undefined);
      }
    } catch (e) {
      const err = e as ErrorApi;
      if (err.estado === 422) { setErrores(err.errores); setEstado({ tipo: 'invalido' }); }
      else if (err.estado === 409) setEstado({ tipo: 'conflicto', mensaje: err.message });
      else setEstado({ tipo: 'error', mensaje: err.message });
    } finally {
      enCurso.current = false;
      if (repetir.current) { repetir.current = false; guardar(); }
    }
  }, [id]);

  /** Aplica un cambio sobre una copia de la configuración y programa el guardado. */
  const editar = useCallback((cambio: (c: Config) => void) => {
    if (!ultima.current) return;
    const copia = structuredClone(ultima.current);
    cambio(copia);
    ultima.current = copia;
    setConfig(copia);
    setEstado({ tipo: 'pendiente' });
    window.clearTimeout(temporizador.current);
    temporizador.current = window.setTimeout(guardar, ESPERA_MS);
  }, [guardar]);

  /** Mensaje de error del servidor para una ruta como "general.nombre" o "fases.2.minutos". */
  const error = useCallback((ruta: string) => errores.find(e => e.campo === 'config.' + ruta)?.mensaje, [errores]);

  return { config, resumen, estado, errores, errorCarga, editar, error, recargar: cargar, reintentar: guardar };
}

export type Editor = ReturnType<typeof useProcedimiento>;
