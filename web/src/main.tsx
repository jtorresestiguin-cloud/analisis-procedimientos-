import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { MODO_NAVEGADOR } from './api';
import { App } from './App';
import './estilos.css';

createRoot(document.getElementById('raiz')!).render(<StrictMode><App /></StrictMode>);

// En la versión publicada, empieza a cargar el motor mientras se pinta la página
if (MODO_NAVEGADOR) import('./navegador/motor').then(m => m.iniciarMotor()).catch(() => undefined);
