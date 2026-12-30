// PAD · Paso 2 de la lista: llamar en un bucle cada 5 s. Devuelve ESPERANDO, ERROR: ... o el TSV completo.
function ExecuteScript() {
  const r = window.__ofs;
  if (!r) return 'ESPERANDO';
  if (r.error) return 'ERROR: ' + r.error + (r.fechas ? ' (fechas en pantalla: ' + r.fechas.join(', ') + ')' : '');
  return window.__ofsTsv;
}
