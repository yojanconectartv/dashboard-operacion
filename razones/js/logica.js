import { RAZONES } from './razones.js?v=20261216a';

const OFS = new Set(RAZONES.map(r => r.ofs));

export function normalizarCedula(txt) {
  const limpio = String(txt ?? '').replace(/[\s.\-]/g, '');
  if (!/^\d{5,12}$/.test(limpio)) throw new Error('Cédula inválida');
  return limpio;
}

export const correoInterno = cedula => `${cedula}@razones.local`;

export function limpiarOrden(txt) {
  return String(txt ?? '').trim().split('_')[0];
}

export function validarSolicitud({ tipo = 'razon', cuenta, orden, motivo, foto, soporte }) {
  const errores = [];
  if (!/^\d{4,12}$/.test(String(cuenta ?? '').trim())) errores.push('Escribe el número de cuenta (solo números).');
  if (!/^\d{5,12}$/.test(limpiarOrden(orden))) errores.push('Escribe el número de orden (solo números).');
  if (!OFS.has(motivo)) errores.push('Escoge una razón de la lista de OFS.');
  if (!foto) errores.push('Falta la foto de la fachada.');
  if (tipo !== 'gestion' && !soporte) errores.push('Falta la captura o grabación.');
  return errores;
}

export function hace(fechaISO, ahora = new Date()) {
  if (!fechaISO) return '';
  const min = Math.floor((ahora - new Date(fechaISO)) / 60000);
  if (min < 1) return 'ahora';
  if (min < 60) return `hace ${min} min`;
  const fecha = new Date(fechaISO);
  const mismoDia = fecha.toLocaleDateString('es-CO', { timeZone: 'America/Bogota' }) ===
    ahora.toLocaleDateString('es-CO', { timeZone: 'America/Bogota' });
  if (mismoDia) return `hace ${Math.floor(min / 60)} h`;
  const ayer = new Date(ahora - 86400000);
  if (fecha.toLocaleDateString('es-CO', { timeZone: 'America/Bogota' }) ===
    ayer.toLocaleDateString('es-CO', { timeZone: 'America/Bogota' })) return 'ayer';
  return fecha.toLocaleDateString('es-CO', { timeZone: 'America/Bogota', day: 'numeric', month: 'short' });
}

export function planDeReduccion(ancho, alto, max = 1024) {
  const escala = Math.min(1, max / Math.max(ancho, alto));
  return { ancho: Math.round(ancho * escala), alto: Math.round(alto * escala) };
}

// Temporada navideña (hora de Colombia): del 1 de diciembre al 6 de enero.
export function esNavidad(fecha = new Date()) {
  const [m, d] = fecha.toLocaleDateString('en-CA', { timeZone: 'America/Bogota' }).split('-').slice(1).map(Number);
  return m === 12 || (m === 1 && d <= 6);
}
