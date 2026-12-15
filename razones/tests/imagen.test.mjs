import { test } from 'node:test';
import assert from 'node:assert/strict';
import { calidadesJPEG, tipoSoporte } from '../js/imagen.js';
import { planDeReduccion } from '../js/logica.js';

test('calidadesJPEG escoge la primera calidad que cabe', async () => {
  const tam = { 0.8: 300000, 0.7: 200000, 0.6: 140000, 0.5: 100000, 0.4: 80000 };
  assert.equal(await calidadesJPEG(q => tam[q]), 0.6);
});
test('calidadesJPEG falla si ninguna cabe', async () => {
  await assert.rejects(calidadesJPEG(() => 200000), /La foto es muy pesada/);
});
test('planDeReduccion vertical', () => assert.deepEqual(planDeReduccion(3000, 4000), { ancho: 768, alto: 1024 }));
test('tipoSoporte', () => {
  assert.equal(tipoSoporte({ type: 'image/png', size: 5e6 }), 'imagen');
  assert.equal(tipoSoporte({ type: 'audio/mp4', size: 1e6 }), 'audio');
  assert.equal(tipoSoporte({ type: 'audio/ogg', size: 1e6 }), 'audio');
  assert.throws(() => tipoSoporte({ type: 'audio/mp4', size: 3e6 }), /2 MB/);
  assert.throws(() => tipoSoporte({ type: 'video/mp4', size: 1e6 }), /imagen o un audio/);
});
