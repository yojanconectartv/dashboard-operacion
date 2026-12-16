import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';

// Supabase (pg_safeupdate) rechaza DELETE/UPDATE sin WHERE cuando vienen de la app.
test('ningún DELETE ni UPDATE de las funciones va sin WHERE', () => {
  for (const f of ['schema.sql', 'mantenimiento.sql']) {
    const sql = fs.readFileSync(new URL(`../supabase/${f}`, import.meta.url), 'utf8');
    const sentencias = sql.split(';').map(s => s.replace(/--.*$/gm, '').trim()).filter(s => /^(delete|update)\b/i.test(s.split('\n').pop().trim()) || /\b(delete from|update)\b/i.test(s));
    for (const s of sentencias) {
      const m = s.match(/\b(delete from|update)\s[\s\S]*$/i);
      if (!m || /^update\s+(public\.)?usuarios u set/i.test(m[0]) && /where/i.test(m[0])) continue;
      if (/on conflict/i.test(s)) continue;
      assert.match(m[0], /\bwhere\b/i, `${f}: falta WHERE en: ${m[0].slice(0, 80)}`);
    }
  }
});
