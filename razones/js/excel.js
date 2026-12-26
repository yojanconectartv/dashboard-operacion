// Excel de "Razonadas en OFS" (cruce diario de OFS contra la app: todas las órdenes razonadas).
import { RAZONES } from './razones.js?v=20261226c';

const texto = ofs => (ofs ? RAZONES.find(r => r.ofs === ofs)?.texto ?? ofs : '');
const fecha = iso => (iso ? iso.split('-').reverse().join('/') : null);
const SITUACION = {
  autorizada: 'Autorizada en la app',
  sin_autorizacion: 'Razonada sin autorización',
  razon_distinta: 'Razón distinta a la autorizada',
  rechazada: 'Rechazada en la app y razonada igual',
};

export function tablaSinAutorizar(filas) {
  const orden = [...filas].sort((a, b) => b.fecha.localeCompare(a.fecha) || String(a.orden).localeCompare(String(b.orden)));
  const autorizada = t => (t === 'autorizada' ? 'Sí' : t === 'razon_distinta' ? 'Sí, con otra razón' : 'No');
  return [['Fecha', 'Orden', 'Técnico (OFS)', 'Supervisor', 'Razón en OFS', 'Razón en la app', '¿Autorizada?', 'Situación', 'Autorizó / respondió'],
    ...orden.map(f => [fecha(f.fecha), String(f.orden), f.tecnico ?? '', f.supervisor ?? '', texto(f.motivo_ofs), texto(f.motivo_app),
      autorizada(f.tipo), SITUACION[f.tipo] ?? f.tipo, f.respondio ?? ''])];
}

export function resumenSinAutorizar(filas) {
  const fechas = filas.map(f => f.fecha).sort();
  return {
    total: filas.length,
    autorizadas: filas.filter(f => f.tipo === 'autorizada').length,
    sin: filas.filter(f => f.tipo === 'sin_autorizacion').length,
    distinta: filas.filter(f => f.tipo === 'razon_distinta').length,
    rechazada: filas.filter(f => f.tipo === 'rechazada').length,
    desde: fecha(fechas[0] ?? null), hasta: fecha(fechas[fechas.length - 1] ?? null),
  };
}

// Solo navegador: arma el .xlsx con SheetJS y lo descarga.
export async function descargarExcel(tabla, nombre) {
  const XLSX = await import('https://cdn.jsdelivr.net/npm/xlsx@0.18.5/+esm');
  const ws = XLSX.utils.aoa_to_sheet(tabla);
  ws['!cols'] = [{ wch: 11 }, { wch: 12 }, { wch: 32 }, { wch: 28 }, { wch: 36 }, { wch: 36 }, { wch: 18 }, { wch: 36 }, { wch: 28 }];
  ws['!autofilter'] = { ref: `A1:I${tabla.length}` };
  const wb = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(wb, ws, 'Razonadas en OFS');
  XLSX.writeFile(wb, nombre);
}
