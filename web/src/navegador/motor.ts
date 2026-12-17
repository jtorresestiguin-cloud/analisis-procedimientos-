// Modo navegador: ejecuta el código Python del servidor (esquemas, catálogo y cálculos) con Pyodide
// y guarda los procedimientos en el almacenamiento local del navegador.
import init from '../../../servidor/src/analisis/__init__.py?raw';
import calculos from '../../../servidor/src/analisis/calculos.py?raw';
import catalogo from '../../../servidor/src/analisis/catalogo.py?raw';
import errores from '../../../servidor/src/analisis/errores.py?raw';
import esquemas from '../../../servidor/src/analisis/esquemas.py?raw';
import apiNavegador from './api_navegador.py?raw';

const PYODIDE = 'https://cdn.jsdelivr.net/pyodide/v0.27.2/full/';
const CLAVE = 'analisis-procedimientos:almacen';

type Py = { runPython: (c: string) => unknown; loadPackage: (p: string[]) => Promise<void>; FS: { mkdirTree: (p: string) => void; writeFile: (p: string, d: string) => void }; globals: { get: (n: string) => (...a: string[]) => string } };
let motor: Promise<(...a: string[]) => string> | null = null;
let memoria = '';   // por si el navegador no permite almacenamiento local

function leer(): string { try { return localStorage.getItem(CLAVE) ?? memoria; } catch { return memoria; } }
function escribir(v: string) { memoria = v; try { localStorage.setItem(CLAVE, v); } catch { /* sin almacenamiento */ } }

async function arrancar() {
  const { loadPyodide } = await import(/* @vite-ignore */ PYODIDE + 'pyodide.mjs');
  const py: Py = await loadPyodide({ indexURL: PYODIDE });
  await py.loadPackage(['pydantic']);
  py.FS.mkdirTree('/app/analisis');
  const fuentes: Record<string, string> = { '__init__.py': init, 'esquemas.py': esquemas, 'catalogo.py': catalogo, 'calculos.py': calculos, 'errores.py': errores };
  for (const [n, s] of Object.entries(fuentes)) py.FS.writeFile('/app/analisis/' + n, s);
  py.FS.writeFile('/app/api_navegador.py', apiNavegador);
  py.runPython("import sys; sys.path.insert(0, '/app'); from api_navegador import atender");
  return py.globals.get('atender');
}

export function iniciarMotor() { return (motor ??= arrancar().catch(e => { motor = null; throw e; })); }

export async function atenderEnNavegador(metodo: string, ruta: string, cuerpo?: unknown): Promise<{ estado: number; cuerpo: unknown }> {
  const atender = await iniciarMotor();
  const r = JSON.parse(atender(metodo, ruta, cuerpo === undefined ? '' : JSON.stringify(cuerpo), leer()));
  if (metodo !== 'GET' && r.estado < 400) escribir(JSON.stringify(r.almacen));
  return { estado: r.estado, cuerpo: r.cuerpo };
}
