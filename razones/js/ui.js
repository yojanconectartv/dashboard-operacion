// Ayudantes de pantalla compartidos.
import { LOGO } from './config.js?v=20261222b';

export const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

export function cabecera({ sub = '', titulo, extra = '', volver = false }) {
  return `<header class="cab">
    <div class="logo"><img src="${LOGO}" alt="Conectar"></div>
    ${volver ? '<button class="volver" data-volver>‹ Volver</button>' : ''}
    ${sub ? `<div class="sub">${esc(sub)}</div>` : ''}
    <h1>${esc(titulo)}</h1>${extra}
    <div class="luces a" aria-hidden="true"></div><div class="luces b" aria-hidden="true"></div>
  </header>`;
}

export function pintar(html) {
  const app = document.getElementById('app');
  app.innerHTML = html;
  window.scrollTo(0, 0);
  return app;
}

export function mensajeError(e) {
  const m = e?.message || String(e);
  if (/Invalid login credentials/i.test(m)) return 'Cédula o contraseña incorrecta.';
  if (/already registered|already exists/i.test(m)) return 'Esa cédula ya tiene cuenta. Entra con tu contraseña.';
  if (/Password should be/i.test(m)) return 'La contraseña debe tener al menos 6 caracteres.';
  if (/duplicate key.*orden/i.test(m)) return 'Ya enviaste esa orden y sigue pendiente. Espera la respuesta en «Mis solicitudes».';
  if (/could not be decoded|decode/i.test(m)) return 'No pude leer esa foto. Tómala otra vez con la cámara.';
  if (/Failed to fetch|NetworkError/i.test(m)) return 'Sin conexión. Revisa los datos o el wifi e intenta de nuevo.';
  return m;
}
