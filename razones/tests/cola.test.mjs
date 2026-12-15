import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ordenarCola, filtrar, respondidasDesde } from '../js/cola.js';

const ahora = new Date('2026-12-15T12:30:00-05:00');
const yo = 'yo';
const filas = [
  { id: 1, orden: '9509421', cuenta: '57699323', tecnico: 'Roselver Acosta', creado_en: '2026-12-15T12:26:00-05:00' },
  { id: 2, orden: '9492380', cuenta: '11112222', tecnico: 'Medina Torres Edilfonso', creado_en: '2026-12-15T12:19:00-05:00',
    revisando_por: 'otro', revisando_nombre: 'Lina Rojas', revisando_desde: '2026-12-15T12:28:00-05:00' },
  { id: 3, orden: '483965424', cuenta: '33334444', tecnico: 'Juan Andrés Salcedo', creado_en: '2026-12-15T12:12:00-05:00',
    revisando_por: 'otro', revisando_nombre: 'Lina Rojas', revisando_desde: '2026-12-15T12:20:00-05:00' },
];

test('ordenarCola: más antigua primero, las que revisa otro al final', () => {
  const r = ordenarCola(filas, ahora, yo);
  assert.deepEqual(r.map(f => f.id), [3, 1, 2]);
  assert.equal(r[2].revisa, 'Lina Rojas');
  assert.equal(r[0].revisa, undefined, 'una marca de más de 5 min cuenta como libre');
});
test('ordenarCola: la que reviso yo no se marca como de otro', () => {
  const r = ordenarCola([{ ...filas[1], revisando_por: yo }], ahora, yo);
  assert.equal(r[0].revisa, undefined);
});
test('filtrar por técnico sin tildes ni mayúsculas', () => {
  assert.deepEqual(filtrar(filas, 'salcedo').map(f => f.id), [3]);
  assert.deepEqual(filtrar(filas, 'ANDRES').map(f => f.id), [3]);
});
test('filtrar por orden o cuenta parcial', () => {
  assert.deepEqual(filtrar(filas, '9509').map(f => f.id), [1]);
  assert.deepEqual(filtrar(filas, '1111').map(f => f.id), [2]);
  assert.equal(filtrar(filas, '').length, 3);
});
test('respondidasDesde detecta las que salieron de la lista', () => {
  assert.deepEqual(respondidasDesde([1, 2, 3], [{ id: 2 }]), [1, 3]);
});
