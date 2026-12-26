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

test('agruparPorSupervisor: grupos con conteo, el del supervisor que entra primero, sin supervisor al final', async () => {
  const { agruparPorSupervisor } = await import('../js/cola.js');
  const fs = [
    { id: 1, supervisor: 'William Reina' }, { id: 2, supervisor: 'Darwin Suárez' }, { id: 3, supervisor: null },
    { id: 4, supervisor: 'William Reina' }, { id: 5, supervisor: 'Alexander Pedraza' },
  ];
  assert.deepEqual(agruparPorSupervisor(fs).map(g => [g.supervisor, g.filas.map(f => f.id)]),
    [['Alexander Pedraza', [5]], ['Darwin Suárez', [2]], ['William Reina', [1, 4]], ['Sin supervisor', [3]]]);
  assert.deepEqual(agruparPorSupervisor(fs, 'William Reina').map(g => g.supervisor)[0], 'William Reina');
  assert.deepEqual(agruparPorSupervisor([]), []);
});

test('traerTodas: pide tandas hasta el final y no repite filas', async () => {
  const { traerTodas } = await import('../js/cola.js');
  const base = Array.from({ length: 2350 }, (_, i) => ({ id: i }));
  const pedidos = [];
  const r = await traerTodas(async (a, b) => { pedidos.push([a, b]); return { data: base.slice(Math.max(0, a - 1), b + 1), error: null }; });
  assert.deepEqual(r, base);
  assert.deepEqual(pedidos, [[0, 999], [1000, 1999], [2000, 2999]]);
  await assert.rejects(traerTodas(async () => ({ data: null, error: new Error('x') })), /x/);
});

test('buscar registros por nombre (sin tildes, en cualquier orden) o por cédula', async () => {
  const { buscarUsuarios } = await import('../js/cola.js');
  const us = [
    { id: 1, nombre: 'Juan Andrés Salcedo', cedula: '1110000002' },
    { id: 2, nombre: 'Pedro Ríos', cedula: '1110000009' },
    { id: 3, nombre: 'Andrea Ríos Salcedo', cedula: '93123456' },
  ];
  assert.deepEqual(buscarUsuarios(us, 'andres').map(u => u.id), [1]);
  assert.deepEqual(buscarUsuarios(us, 'RIOS').map(u => u.id), [2, 3]);
  assert.deepEqual(buscarUsuarios(us, 'salcedo juan').map(u => u.id), [1]);
  assert.deepEqual(buscarUsuarios(us, '93123').map(u => u.id), [3]);
  assert.deepEqual(buscarUsuarios(us, '1.110.000.009').map(u => u.id), [2]);
  assert.deepEqual(buscarUsuarios(us, '  ').map(u => u.id), [1, 2, 3]);
  assert.deepEqual(buscarUsuarios(us, 'zz').map(u => u.id), []);
});
