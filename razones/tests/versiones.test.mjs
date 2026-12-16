import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';

// Cada archivo propio se importa con la misma versión (?v=) en todas partes: así el celular
// no se queda con una copia vieja y no se cargan dos copias del mismo módulo.
test('imports locales con la misma versión', () => {
  const dir = new URL('../js/', import.meta.url);
  const versiones = new Set();
  for (const f of fs.readdirSync(dir).filter(f => f.endsWith('.js'))) {
    const src = fs.readFileSync(new URL(f, dir), 'utf8');
    for (const m of src.matchAll(/(?:from|import\()\s*'(\.\/[^']+)'/g)) {
      const v = m[1].match(/\.js\?v=([\w-]+)$/);
      assert.ok(v, `${f}: import sin versión ${m[1]}`);
      versiones.add(v[1]);
    }
  }
  const html = fs.readFileSync(new URL('../index.html', import.meta.url), 'utf8');
  for (const m of html.matchAll(/(?:href|src)="((?:app\.css|js\/app\.js)[^"]*)"/g)) versiones.add(m[1].split('?v=')[1]);
  assert.equal(versiones.size, 1, [...versiones].join(', '));
});
