// Recorre varios días seguidos en la Vista de lista de OFS y descarga las razones No Done de cada uno
// (ofs_nodone_<AAAA-MM-DD>.json en Descargas). Requiere haber cargado antes tools/ofs_nodone.js (ofsNoDone, ofsNoDoneDescargar)
// en window. Corre en segundo plano: arranca con  window.__ndJob = ofsNoDoneRango('2026-12-01', '2026-12-13')
// y se consulta el avance en window.__ndEstado. Empieza con la lista en pantalla en el primer día. Solo lee.
window.ofsNoDoneRango = async function (desde, hasta) {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const est = window.__ndEstado = { dias: [], actual: null, error: null, fin: false };
  const fechasLista = () => [...new Set([...document.querySelectorAll('.oj-datagrid-databody .oj-datagrid-cell')].map(c => c.textContent.trim()).filter(t => /^\d\d\/\d\d\/\d\d$/.test(t)))];
  const sig = () => [...document.querySelectorAll('button,[role=button]')].find(b => (b.getAttribute('aria-label') || b.title || b.textContent).trim() === 'Siguiente' && b.offsetParent);
  for (let d = new Date(desde + 'T12:00:00'); d <= new Date(hasta + 'T12:00:00'); d.setDate(d.getDate() + 1)) {
    const iso = d.toISOString().slice(0, 10), corto = iso.slice(8, 10) + '/' + iso.slice(5, 7) + '/' + iso.slice(2, 4);
    est.actual = iso;
    let f = []; for (let i = 0; i < 40; i++) { f = fechasLista(); if (f.length) break; await sleep(500); }
    if (f.length && (f.length !== 1 || f[0] !== corto)) { est.error = `La lista muestra ${f.join(',')} y se esperaba ${corto}`; break; }
    if (!f.length) est.dias.push({ dia: iso, vacio: true });
    else {
      window.__nodone = []; window.__ndpend = null;
      const r = await window.ofsNoDone(999, 0);
      if (window.__ndError) { est.error = window.__ndError; const dl = window.ofsNoDoneDescargar(`ofs_nodone_${iso}_parcial.json`); est.dias.push({ dia: iso, parcial: dl.filas }); break; }
      if (!r.no_completadas) est.dias.push({ dia: iso, aviso: 'sin no completadas leídas' });
      const ok = (window.__nodone || []).filter(x => x.ok).length;
      const dl = window.ofsNoDoneDescargar(`ofs_nodone_${iso}.json`);
      est.dias.push({ dia: iso, no_completadas: r.no_completadas, ok, archivo: dl.archivo });
      await sleep(2000);
    }
    if (iso === hasta) break;
    const b = sig(); if (!b) { est.error = 'No encontré el botón Siguiente'; break; }
    b.click(); await sleep(8000);
  }
  est.fin = true; return est;
};
