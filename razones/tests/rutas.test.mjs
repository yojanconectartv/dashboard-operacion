import { test } from 'node:test';
import assert from 'node:assert/strict';
import { pantallaInicial } from '../js/rutas.js';

test('sin sesión → entrar', () => assert.equal(pantallaInicial(false, null), 'entrar'));
test('sesión sin ficha → registro (terminar registro)', () => assert.equal(pantallaInicial(true, null), 'registro'));
test('pendiente → espera', () => assert.equal(pantallaInicial(true, { rol: 'tecnico', estado: 'pendiente' }), 'espera'));
test('rechazado o inactivo → bloqueado', () => {
  assert.equal(pantallaInicial(true, { rol: 'tecnico', estado: 'rechazado' }), 'bloqueado');
  assert.equal(pantallaInicial(true, { rol: 'supervisor', estado: 'inactivo' }), 'bloqueado');
});
test('roles activos', () => {
  assert.equal(pantallaInicial(true, { rol: 'tecnico', estado: 'activo' }), 'tecnico');
  for (const rol of ['supervisor', 'interventor', 'backoffice'])
    assert.equal(pantallaInicial(true, { rol, estado: 'activo' }), 'encargado');
  assert.equal(pantallaInicial(true, { rol: 'admin', estado: 'activo' }), 'admin');
});
