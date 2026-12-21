// Excel de "Sin autorizar en OFS" (cruce diario de OFS contra la app).
import { RAZONES } from './razones.js?v=20261221g';

const texto = ofs => (ofs ? RAZONES.find(r => r.ofs === ofs)?.texto ?? ofs : '');
const fecha = iso => (iso ? iso.split('-').reverse().join('/') : null);
const SITUACION = {
  sin_autorizacion: 'Razonada sin autorización',
  razon_distinta: 'Razón distinta a la autorizada',
  rechazada: 'Rechazada en la app y razonada igual',
};

export function tablaSinAutorizar(filas) {
  const orden = [...filas].sort((a, b) => b.fecha.localeCompare(a.fecha) || String(a.orden).localeCompare(String(b.orden)));
  return [['Fecha', 'Orden', 'Técnico (OFS)', 'Razón en OFS', 'Razón en la app', 'Situación'],
    ...orden.map(f => [fecha(f.fecha), String(f.orden), f.tecnico ?? '', texto(f.motivo_ofs), texto(f.motivo_app), SITUACION[f.tipo] ?? f.tipo])];
}

export function resumenSinAutorizar(filas) {
  const fechas = filas.map(f => f.fecha).sort();
  return {
    total: filas.length,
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
  ws['!cols'] = [{ wch: 11 }, { wch: 12 }, { wch: 32 }, { wch: 36 }, { wch: 36 }, { wch: 36 }];
  ws['!autofilter'] = { ref: `A1:F${tabla.length}` };
  const wb = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(wb, ws, 'Sin autorizar');
  XLSX.writeFile(wb, nombre);
}
