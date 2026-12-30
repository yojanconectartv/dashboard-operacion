// PAD · Paso 2 de razones No Done: llamar en un bucle cada 10 s. Devuelve ESPERANDO n, ERROR: ... o el JSON.
function ExecuteScript() {
  const f = window.__ndFin;
  if (!f) return 'ESPERANDO ' + (window.__nodone || []).length;
  if (!f.ok) return 'ERROR: ' + f.error;
  return JSON.stringify(window.__nodone || []);
}
