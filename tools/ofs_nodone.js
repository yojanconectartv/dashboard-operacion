// Lee la razón "No Done Razones" de cada actividad No completado de la Vista de lista de OFS (Consola de despacho).
// Solo LEE: abre el detalle de cada orden, toma el campo y vuelve a la lista. La columna no existe en la Vista de lista,
// por eso hay que entrar al detalle. Uso (javascript_tool, en la Vista de lista con la fecha elegida):
//   <contenido de este archivo>
//   await ofsNoDone(12, 0), luego ofsNoDone(12, 12)...  → {no_completadas, leidas, ok, acumuladas}; lo leído se acumula en
//   window.__nodone = [{ot, recurso, ot_detalle, razon, notas_cierre, ok}] y se descarga con ofsNoDoneDescargar('ofs_nodone_<día>.json').
// ok=false si el detalle abierto no es el de esa orden (no usar esa razón).
async function ofsNoDone(maxN, desde) {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const norm = el => (el.textContent || '').replace(/\s+/g, ' ').trim();
  const grid0 = () => document.getElementById('datagrid-top') || document.querySelector('oj-data-grid');
  const esperar = async (f, ms) => { for (let t = 0; t < ms; t += 250) { const v = f(); if (v) return v; await sleep(250); } return null; };
  const scroller = g => { let e = g.querySelector('.oj-datagrid-cell').parentElement; while (e && !(e.scrollHeight > e.clientHeight + 5 || e.scrollWidth > e.clientWidth + 5)) e = e.parentElement; return e; };
  // 1) lista de OT no completadas (columna Orden de trabajo) leyendo la tabla completa
  const leerTabla = async () => {
    const g = grid0(), sc = scroller(g), mapa = new Map(), cab = new Map();
    const rec = () => {
      for (const c of g.querySelectorAll('.oj-datagrid-databody .oj-datagrid-cell')) {
        const p = c.parentElement.getBoundingClientRect(), r = c.getBoundingClientRect();
        mapa.set(Math.round(r.top - p.top) + '|' + Math.round(r.left - p.left), norm(c));
      }
      for (const h of g.querySelectorAll('.oj-datagrid-column-header-cell')) { const p = h.parentElement.getBoundingClientRect(); const x = Math.round(h.getBoundingClientRect().left - p.left); if (norm(h)) cab.set(norm(h), x); }
    };
    for (let L = 0; L < 12; L++) {
      sc.scrollTop = 0; await sleep(400);
      for (let q = 0; q < 200; q++) { rec(); const a = sc.scrollTop; sc.scrollTop += sc.clientHeight * 0.8; await sleep(300); if (sc.scrollTop === a) { rec(); break; } }
      const a = sc.scrollLeft; sc.scrollLeft += sc.clientWidth * 0.9; await sleep(500); if (sc.scrollLeft === a) break;
    }
    sc.scrollLeft = 0; sc.scrollTop = 0;
    const xE = cab.get('Estado'), xO = cab.get('Orden de trabajo'), xR = cab.get('Recurso');
    const filas = {};
    for (const [k, v] of mapa) { const [y, x] = k.split('|').map(Number); (filas[y] = filas[y] || {})[x] = v; }
    window.__ndfilas = Object.fromEntries(Object.entries(filas).map(([y, f]) => [y, f[xR]])); window.__ndxR = xR;
    return Object.entries(filas).map(([y, f]) => ({ y: +y, estado: f[xE], ot: f[xO], recurso: f[xR] })).filter(f => f.estado === 'No completado' && f.ot)
      .filter((f, i, a) => a.findIndex(g => g.ot === f.ot) === i);   // la tabla puede correrse durante la lectura y repetir filas
  };
  // la lista del día se lee una vez (desde = 0) y se reutiliza en las tandas siguientes
  window.__ndError = null;
  const pend = (desde && window.__ndpend) ? window.__ndpend : (window.__ndpend = await leerTabla());
  const out = [];
  const lista = window.__ndSolo ? pend.filter(f => window.__ndSolo.has(f.ot)) : pend;   // __ndSolo: reintentar solo esas OT
  for (const f of lista.slice(desde || 0, (desde || 0) + (maxN || 999))) {
    const g = grid0(), sc = scroller(g);
    sc.scrollLeft = 0;
    // OFS carga las filas por partes: al volver del detalle solo hay ~250; bajar poco a poco hasta que exista la fila
    for (let i = 0; i < 60 && sc.scrollHeight < f.y + 200; i++) { sc.scrollTop = sc.scrollHeight; await sleep(600); }
    sc.scrollTop = Math.max(0, f.y - 60);
    // las listas largas tardan en dibujar las filas, y al volver del detalle la tabla se redibuja corrida unos píxeles.
    // El corrimiento se calcula comparando los técnicos visibles con los leídos al principio; el detalle comprueba luego la orden.
    const pos = c => { const p = c.parentElement.getBoundingClientRect(), r = c.getBoundingClientRect(); return [Math.round(r.top - p.top), Math.round(r.left - p.left)]; };
    const buscar = () => {
      const cs = [...g.querySelectorAll('.oj-datagrid-databody .oj-datagrid-cell')];
      // solo las filas cercanas: OFS puede reordenar las órdenes de la misma hora en otras partes de la lista
      const vis = cs.map(c => [pos(c), c]).filter(([[y, x]]) => x === window.__ndxR && Math.abs(y - f.y) < 450).map(([[y], c]) => [y, norm(c)]);
      window.__ndDiag = { ot: f.ot, y: f.y, sh: sc.scrollHeight, st: Math.round(sc.scrollTop), vis: vis.length };
      if (vis.length < 5) return null;
      // puntaje de cada corrimiento posible; si la lectura inicial guardó filas en dos posiciones, varios calzan:
      // se prueban de mejor a peor hasta uno que caiga justo en una fila del mismo técnico
      const cand = [];
      for (let d = -400; d <= 400; d++) {
        const n = vis.filter(([y, t]) => window.__ndfilas[y - d] === t).length;
        if (n >= vis.length * 0.7) cand.push([n, d]);
      }
      cand.sort((p, q) => q[0] - p[0] || Math.abs(p[1]) - Math.abs(q[1]));
      Object.assign(window.__ndDiag, { cand: cand.slice(0, 4) });
      const elegido = cand.find(([, d]) => vis.some(([y, t]) => y === f.y + d && t === f.recurso));
      if (!elegido) return null;
      const y0 = f.y + elegido[1];
      return cs.find(c => { const [y, x] = pos(c); return y === y0 && x === 0; });
    };
    const btn = await esperar(buscar, 6000);
    const b = btn && (btn.querySelector('[role=button], button') || btn);
    if (!b) { out.push({ ot: f.ot, error: 'no encontré la fila' }); continue; }
    b.click(); await sleep(1500);
    const det = await esperar(() => [...document.querySelectorAll('a, button, span')].find(e => norm(e) === 'Detalles' && e.offsetParent), 4000);
    if (!det) { out.push({ ot: f.ot, error: 'sin tarjeta' }); continue; }
    det.click();
    window.__ndError = null;
    const ok = await esperar(() => document.title.startsWith('Detalles de actividad') && /OT No\.:/.test(document.body.innerText), 10000);
    const t = document.body.innerText;
    const campo = (n) => (t.match(new RegExp(n + '\\s*\\n([^\\n]*)')) || [])[1]?.trim() || '';
    const otLeida = campo('OT No\\.:');
    out.push({ ot: f.ot, recurso: f.recurso, ot_detalle: otLeida, razon: campo('No Done Razones'), notas_cierre: campo('Notas Cierre').slice(0, 200), ok: !!ok && otLeida === f.ot });
    // volver a la lista solo si de verdad se abrió el detalle (si no, "atrás" sacaría de la consola)
    if (document.title.startsWith('Detalles')) history.back();
    else document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
    const vuelta = await esperar(() => grid0() && grid0().querySelector('.oj-datagrid-databody .oj-datagrid-cell') && !document.title.startsWith('Detalles'), 15000);
    if (!vuelta) { window.__ndError = 'No volví a la lista después de la orden ' + f.ot + ' (página: ' + document.title + ')'; break; }
    await sleep(1500);
  }
  window.__nodone = (window.__nodone || []).filter(x => !out.some(o => o.ot === x.ot)).concat(out);
  return { no_completadas: pend.length, leidas: out.length, ok: out.filter(o => o.ok).length, acumuladas: window.__nodone.length };
}

// Descarga a Descargas lo acumulado en window.__nodone como JSON y lo vacía.
function ofsNoDoneDescargar(archivo) {
  const datos = window.__nodone || [];
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify(datos)], { type: 'application/json' }));
  a.download = archivo; document.body.appendChild(a); a.click(); a.remove();
  window.__nodone = []; window.__ndpend = null;
  return { archivo, filas: datos.length, con_razon: datos.filter(d => d.ok && d.razon).length };
}
