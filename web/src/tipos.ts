// Tipos equivalentes al esquema del servidor (servidor/src/analisis/esquemas.py)
export type Etapa = 'Iniciación' | 'Instrucción' | 'Finalización' | 'Revisión';
export const ETAPAS: Etapa[] = ['Iniciación', 'Instrucción', 'Finalización', 'Revisión'];

export interface DatosGenerales {
  nombre: string; organo: string; sia: string;
  plazo: number; unidad_plazo: 'meses' | 'habiles' | 'naturales';
  computo: 'solicitud' | 'oficio'; silencio: 'estimatorio' | 'desestimatorio';
  suspender_subsanacion: boolean;
  solicitudes_anuales: number; perfil_mensual: number[];
  dias_habiles_anuales: number; jornada_minutos: number; horas_anuales: number;
}
export interface Grupo { id: string; nombre: string; coste_anual: number }
export interface Asignacion { grupo: string; personas: number }
export interface Subsanacion { pct: number; plazo: number }
export interface Fase {
  id: string; nombre: string; etapa: Etapa; base_legal: string; activa: boolean;
  minutos: number; personal: Asignacion[]; dedicacion: number; espera: number; pct_aplica: number;
  subsanacion: Subsanacion | null; pendientes_iniciales: number;
}
export type Accion = 'archivo' | 'desistimiento' | 'denegacion' | 'volver' | 'saltar' | 'activar';
export const ACCIONES: Record<Accion, { l: string; destino: boolean }> = {
  archivo: { l: 'Terminar: archivo', destino: false },
  desistimiento: { l: 'Terminar: desistimiento', destino: false },
  denegacion: { l: 'Resolución desfavorable (sigue la tramitación)', destino: false },
  volver: { l: 'Volver a una fase', destino: true },
  saltar: { l: 'Saltar a una fase', destino: true },
  activar: { l: 'Exigir una fase opcional', destino: true },
};
export interface Regla { id: string; fase: string; condicion: string; pct: number; accion: Accion; destino: string | null; activa: boolean }
export interface TipoCarga { n: number; descripcion: string; coste_unitario: number }
export interface Carga { id: string; documento: string; fase: string; tipo: number; cantidad: number }
export interface Medida {
  id: string; tipo: 'automatizacion' | 'simplificacion'; nombre: string; descripcion: string; fase: string;
  parametro: 'minutos' | 'subsanacion' | 'espera'; modo: 'porcentaje' | 'valor'; valor: number;
  inversion: number; mantenimiento: number; ahorro_cargas: number;
}
export interface Config {
  general: DatosGenerales; grupos: Grupo[]; fases: Fase[]; reglas: Regla[];
  tipos_carga: TipoCarga[]; cargas: Carga[]; medidas: Medida[];
}
export interface ProcedimientoCompleto { id: number; version: number; creado: string; actualizado: string; config: Config }
export interface ProcedimientoResumen { id: number; nombre: string; organo: string; sia: string; fases_activas: number; actualizado: string }
export interface FaseResumen {
  id: string; nombre: string; personas: number; coste_anual_personal: number; coste_imputado: number; coste_hora: number;
  minutos_efectivos: number; capacidad_diaria: number | null; carga_diaria: number; utilizacion: number | null;
}
export interface Resumen {
  plazo_dias_habiles: number; entrada_diaria_media: number; fases: FaseResumen[];
  coste_personal_anual: number; coste_por_expediente: number | null;
  cargas: { por_expediente: number; anual: number; detalle: { id: string; coste_unitario: number; coste_expediente: number }[] };
}
export interface Catalogo { fases: (Partial<Fase> & { id: string; nombre: string; etapa: Etapa })[]; grupos: Grupo[]; tipos_carga: TipoCarga[]; medidas: Medida[] }
export interface ErrorCampo { campo: string; mensaje: string }
