// PAD · Paso 1 de la lista: arranca la lectura de la Vista de lista que está en pantalla.
// En PAD: Variable %FechaOFS% con la fecha que debe tener la lista, en formato dd/mm/aa (ej. 29/12/26).
function ExecuteScript() {
// Extrae la "Vista de lista" de la Consola de despacho de OFS (la que está en pantalla) y la descarga como TSV.
// Es el comando F12 del usuario, adaptado: solo LEE la página; no envía datos a ningún sitio.
// Uso (javascript_tool, en la pestaña de OFS con la Vista de lista abierta y la fecha elegida):
//   <contenido de este archivo>
//   await ofsDescargar('ofs_actividades_2026-12-02.tsv', '02/12/26')
// Devuelve {filas, estados, fechas, archivo}. Si las fechas de la lista no son la esperada, no descarga y devuelve {error}.
async function ofsDescargar(archivo, fechaEsperada) {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const norm = el => (el.textContent || '').replace(/\s+/g, ' ').trim();
  const grid = document.getElementById('datagrid-top') || document.querySelector('oj-data-grid');
  if (!grid) return {error: 'No encontré la tabla. ¿Está abierta la Vista de lista?'};
  const body = grid.querySelector('.oj-datagrid-databody');
  const celdasDom = () => [...body.querySelectorAll('.oj-datagrid-cell')];
  if (!celdasDom().length) return {error: 'La tabla no tiene celdas cargadas todavía.'};
  const hayScroll = e => e.scrollHeight > e.clientHeight + 5 && /(auto|scroll)/.test(getComputedStyle(e).overflowY);
  let sc = body;
  for (let e = celdasDom()[0].parentElement; e; e = e.parentElement) { if (hayScroll(e)) { sc = e; break; } if (e === grid) break; }
  const mapa = new Map(), xs = new Set(), ys = new Set(), cab = new Map();
  const recolectar = () => {
    for (const c of celdasDom()) {
      const p = c.parentElement.getBoundingClientRect(), r = c.getBoundingClientRect();
      const y = Math.round(r.top - p.top), x = Math.round(r.left - p.left), k = y + '|' + x;
      if (!mapa.has(k)) mapa.set(k, norm(c)); xs.add(x); ys.add(y);
    }
    for (const h of grid.querySelectorAll('.oj-datagrid-column-header-cell')) {
      const p = h.parentElement.getBoundingClientRect();
      const x = Math.round(h.getBoundingClientRect().left - p.left); if (!cab.has(x) && norm(h)) cab.set(x, norm(h));
    }
  };
  const escanearVertical = async () => {
    sc.scrollTop = 0; await sleep(500); let q = 0;
    while (q < 3) {
      recolectar(); const a = sc.scrollTop; sc.scrollTop = a + sc.clientHeight * 0.8; await sleep(400); recolectar();
      if (sc.scrollTop === a) { q++; await sleep(900); } else q = 0;
    }
  };
  sc.scrollLeft = 0; await escanearVertical();
  for (let g = 0; g < 10 && sc.scrollLeft + sc.clientWidth < sc.scrollWidth - 5; g++) {
    const n0 = xs.size; sc.scrollLeft += sc.clientWidth * 0.9; await sleep(600); recolectar();
    if (xs.size === n0) break; await escanearVertical();
  }
  sc.scrollLeft = 0; sc.scrollTop = 0;
  const colXs = [...xs].sort((a, b) => a - b), rowYs = [...ys].sort((a, b) => a - b);
  const cercano = x => { let m = null, d = 4; for (const [hx, t] of cab) if (Math.abs(hx - x) < d) { d = Math.abs(hx - x); m = t; } return m; };
  const enc = colXs.map((x, i) => cercano(x) || `Col${i + 1}`);
  const iDir = enc.indexOf('Dirección campo 1');   // la dirección no se guarda
  const filas = rowYs.map(y => colXs.map((x, i) => (i === iDir ? '' : (mapa.get(y + '|' + x) ?? '')))).filter(f => f.some(v => v));
  const iE = enc.indexOf('Estado'), iF = enc.indexOf('Fecha'); const estados = {}, fechas = {};
  filas.forEach(f => { estados[f[iE]] = (estados[f[iE]] || 0) + 1; fechas[f[iF]] = 1; });
  const fs = Object.keys(fechas);
  if (fechaEsperada && (fs.length !== 1 || fs[0] !== fechaEsperada)) return {error: 'La lista no es del día esperado', fechas: fs, esperado: fechaEsperada};
  const tsv = [enc, ...filas].map(f => f.join('\t')).join('\n');
  window.__ofsTsv = tsv;
  return {filas: filas.length, estados, fechas: fs, archivo, columnas: enc.length};
}

  window.__ofs = null; window.__ofsTsv = null;
  ofsDescargar('lista', '%FechaOFS%').then(r => window.__ofs = r, e => window.__ofs = {error: String(e)});
  return 'INICIADO';
}
