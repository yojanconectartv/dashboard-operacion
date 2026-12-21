import { test } from 'node:test';
import assert from 'node:assert/strict';
import { normalizarCedula, correoInterno, validarSolicitud, hace, planDeReduccion } from '../js/logica.js';
import { RAZONES, razonesDisponibles } from '../js/razones.js';

test('normalizarCedula', () => {
  assert.equal(normalizarCedula(' 1.005.912.707 '), '1005912707');
  assert.throws(() => normalizarCedula('12a'), /Cédula inválida/);
  assert.throws(() => normalizarCedula('123'), /Cédula inválida/);
});
test('correoInterno', () => assert.equal(correoInterno('1005912707'), '1005912707@razones.local'));
test('validarSolicitud exige soportes y motivo OFS', () => {
  const ok = { cuenta: '61408236', orden: '9468065', motivo: 'CLIENTE NO ATIENDE', foto: {}, soporte: {} };
  assert.deepEqual(validarSolicitud(ok), []);
  assert.deepEqual(validarSolicitud({ ...ok, orden: '9468065_1' }), []);
  assert.ok(validarSolicitud({ ...ok, soporte: null }).some(m => /captura o grabación/.test(m)));
  assert.ok(validarSolicitud({ ...ok, foto: null }).some(m => /fachada/.test(m)));
  assert.ok(validarSolicitud({ ...ok, motivo: 'GESTIÓN TERCEROS' }).some(m => /razón/.test(m)));
  assert.ok(validarSolicitud({ ...ok, orden: 'abc' }).some(m => /orden/i.test(m)));
  assert.ok(validarSolicitud({ ...ok, cuenta: '' }).some(m => /cuenta/i.test(m)));
});
test('RAZONES tiene 26 y conserva texto OFS', () => {
  assert.equal(RAZONES.length, 26);
  assert.ok(RAZONES.some(r => r.ofs === 'PROBLEMAS RED EXTERNA / ODN / HFC'));
  assert.ok(!RAZONES.some(r => /EXTENSA|ELITE|ALIADO/i.test(r.ofs)));
  const textos = RAZONES.map(r => r.texto);
  assert.deepEqual(textos, [...textos].sort((a, b) => a.localeCompare(b, 'es')));
});
test('planDeReduccion', () => {
  assert.deepEqual(planDeReduccion(4000, 3000), { ancho: 1024, alto: 768 });
  assert.deepEqual(planDeReduccion(3000, 4000), { ancho: 768, alto: 1024 });
  assert.deepEqual(planDeReduccion(800, 600), { ancho: 800, alto: 600 });
});
test('hace', () => {
  const ahora = new Date('2026-12-15T12:04:00-05:00');
  assert.equal(hace('2026-12-15T12:00:00-05:00', ahora), 'hace 4 min');
  assert.equal(hace('2026-12-15T12:03:50-05:00', ahora), 'ahora');
  assert.equal(hace('2026-12-15T10:00:00-05:00', ahora), 'hace 2 h');
  assert.equal(hace('2026-12-14T10:00:00-05:00', ahora), 'ayer');
});
test('hace sin fecha devuelve vacío', () => assert.equal(hace(null), ''));
test('esNavidad: del 1 de diciembre al 6 de enero', async () => {
  const { esNavidad } = await import('../js/logica.js');
  assert.equal(esNavidad(new Date('2026-12-15T12:00:00-05:00')), true);
  assert.equal(esNavidad(new Date('2026-12-01T00:30:00-05:00')), true);
  assert.equal(esNavidad(new Date('2027-01-06T23:00:00-05:00')), true);
  assert.equal(esNavidad(new Date('2027-01-07T08:00:00-05:00')), false);
  assert.equal(esNavidad(new Date('2026-11-30T23:00:00-05:00')), false);
});
test('validarSolicitud de gestión: solo exige la foto de la fachada', () => {
  const g = { tipo: 'gestion', cuenta: '61408236', orden: '9468065', motivo: 'CLIENTE NO ATIENDE', foto: {}, soporte: null };
  assert.deepEqual(validarSolicitud(g), []);
  assert.ok(validarSolicitud({ ...g, foto: null }).some(m => /fachada/.test(m)));
  assert.ok(validarSolicitud({ ...g, tipo: 'razon' }).some(m => /captura o grabación/.test(m)));
});
test('mensajeError traduce la foto que no se puede leer', async () => {
  const { mensajeError } = await import('../js/ui.js');
  assert.match(mensajeError(new Error('The source image could not be decoded.')), /No pude leer esa foto/);
});
test('razonesDisponibles: solo las activas en la base; si no hay respuesta, todas', () => {
  assert.ok(RAZONES.some(r => r.ofs === 'CLIENTE YA NO DESEA EL SERVICIO' && r.texto === 'Cliente ya no desea el servicio'));
  assert.deepEqual(razonesDisponibles([{ ofs: 'CLIENTE NO ATIENDE' }]).map(r => r.ofs), ['CLIENTE NO ATIENDE']);
  assert.equal(razonesDisponibles(null).length, 26);
  assert.equal(razonesDisponibles([]).length, 26);
});
