import { test } from 'node:test';
import assert from 'node:assert/strict';
import { tablaSinAutorizar, resumenSinAutorizar } from '../js/excel.js';

const filas = [
  { fecha: '2026-12-17', orden: '9512345', tecnico: 'CARLOS PEREZ', motivo_ofs: 'CLIENTE NO ATIENDE', motivo_app: null, tipo: 'sin_autorizacion' },
  { fecha: '2026-12-18', orden: '9512346', tecnico: 'ANA DIAZ', motivo_ofs: 'PERMISOS DE ADMINISTRACION', motivo_app: 'CLIENTE NO ATIENDE', tipo: 'razon_distinta' },
  { fecha: '2026-12-18', orden: '9512347', tecnico: 'LUIS GIL', motivo_ofs: 'CLIENTE NO ATIENDE', motivo_app: 'CLIENTE NO ATIENDE', tipo: 'rechazada' },
];

test('tablaSinAutorizar: encabezados, fechas dd/mm/aaaa, razones legibles y tipo en palabras', () => {
  const t = tablaSinAutorizar(filas);
  assert.deepEqual(t[0], ['Fecha', 'Orden', 'Técnico (OFS)', 'Razón en OFS', 'Razón en la app', 'Situación']);
  assert.deepEqual(t[1], ['18/12/2026', '9512346', 'ANA DIAZ', 'Permisos de administración', 'Cliente no atiende', 'Razón distinta a la autorizada']);
  assert.deepEqual(t[3], ['17/12/2026', '9512345', 'CARLOS PEREZ', 'Cliente no atiende', '', 'Razonada sin autorización']);
  assert.equal(t[2][5], 'Rechazada en la app y razonada igual');
});

test('resumenSinAutorizar: conteos y rango de fechas', () => {
  assert.deepEqual(resumenSinAutorizar(filas), { total: 3, sin: 1, distinta: 1, rechazada: 1, desde: '17/12/2026', hasta: '18/12/2026' });
  assert.deepEqual(resumenSinAutorizar([]), { total: 0, sin: 0, distinta: 0, rechazada: 0, desde: null, hasta: null });
});
