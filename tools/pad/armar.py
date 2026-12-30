"""Arma los scripts para Power Automate Desktop (acción "Ejecutar función JavaScript en la página web").

PAD exige el formato `function ExecuteScript() { ... return texto; }` y no espera promesas, así que cada lectura
se parte en dos: un script que ARRANCA la lectura en segundo plano y otro que se llama en un bucle hasta que
devuelve el resultado. Las funciones de lectura son las mismas de tools/ofs_lista.js y tools/ofs_nodone.js.
PAD reemplaza %Variable% dentro del texto: por eso aquí no puede haber otros signos de porcentaje.

python3 tools/pad/armar.py  → escribe tools/pad/*.js
"""
import pathlib, re
R = pathlib.Path(__file__).resolve().parents[1]
lista = (R / 'ofs_lista.js').read_text(encoding='utf-8')
nodone = (R / 'ofs_nodone.js').read_text(encoding='utf-8')
# ofsDescargar descarga un archivo; para PAD se guarda el TSV en window.__ofs y se devuelve como texto
lista = re.sub(r"\n  const a = document\.createElement\('a'\);.*?return \{filas: filas\.length, estados, fechas: fs, archivo, columnas: enc\.length\};",
               "\n  window.__ofsTsv = tsv;\n  return {filas: filas.length, estados, fechas: fs, archivo, columnas: enc.length};", lista, flags=re.S)
assert 'window.__ofsTsv = tsv' in lista
assert '%' not in lista + nodone

S = {}
S['1_lista_iniciar.js'] = f"""// PAD · Paso 1 de la lista: arranca la lectura de la Vista de lista que está en pantalla.
// En PAD: Variable %FechaOFS% con la fecha que debe tener la lista, en formato dd/mm/aa (ej. 29/12/26).
function ExecuteScript() {{
{lista}
  window.__ofs = null; window.__ofsTsv = null;
  ofsDescargar('lista', '%FechaOFS%').then(r => window.__ofs = r, e => window.__ofs = {{error: String(e)}});
  return 'INICIADO';
}}
"""
S['2_lista_resultado.js'] = """// PAD · Paso 2 de la lista: llamar en un bucle cada 5 s. Devuelve ESPERANDO, ERROR: ... o el TSV completo.
function ExecuteScript() {
  const r = window.__ofs;
  if (!r) return 'ESPERANDO';
  if (r.error) return 'ERROR: ' + r.error + (r.fechas ? ' (fechas en pantalla: ' + r.fechas.join(', ') + ')' : '');
  return window.__ofsTsv;
}
"""
S['3_nodone_iniciar.js'] = f"""// PAD · Paso 1 de razones No Done: con la lista del día en pantalla, abre cada No completado (solo lectura).
function ExecuteScript() {{
{nodone}
  window.__nodone = []; window.__ndpend = null; window.__ndFin = null;
  (async () => {{
    let desde = 0, r;
    do {{ r = await ofsNoDone(12, desde); desde += 12; }} while (desde < r.no_completadas && !window.__ndError);
    window.__ndFin = {{ ok: !window.__ndError, error: window.__ndError, ...r }};
  }})().catch(e => window.__ndFin = {{ ok: false, error: String(e) }});
  return 'INICIADO';
}}
"""
S['4_nodone_resultado.js'] = """// PAD · Paso 2 de razones No Done: llamar en un bucle cada 10 s. Devuelve ESPERANDO n, ERROR: ... o el JSON.
function ExecuteScript() {
  const f = window.__ndFin;
  if (!f) return 'ESPERANDO ' + (window.__nodone || []).length;
  if (!f.ok) return 'ERROR: ' + f.error;
  return JSON.stringify(window.__nodone || []);
}
"""
for n, t in S.items():
    (R / 'pad' / n).write_text(t, encoding='utf-8')
    print(n, len(t))
