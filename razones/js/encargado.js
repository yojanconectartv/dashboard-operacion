// Pantallas de supervisores, interventores, back office (y Yojan): cola, autorizar, historial.
import { sb } from './sesion.js?v=20261226a';
import { cabecera, pintar, esc, mensajeError } from './ui.js?v=20261226a';
import { hace } from './logica.js?v=20261226a';
import { RAZONES } from './razones.js?v=20261226a';
import { ordenarCola, filtrar, respondidasDesde, agruparPorSupervisor, traerTodas } from './cola.js?v=20261226a';
import { tablaSinAutorizar, resumenSinAutorizar, descargarExcel } from './excel.js?v=20261226a';
import { emparejarSupervisor } from './supervisores.js?v=20261226a';
import { salirYVolver } from './app.js?v=20261226a';

const ROL = { supervisor: 'Supervisor', interventor: 'Interventor', backoffice: 'Back office', admin: 'Administrador', tecnico: 'Técnico' };
const textoRazon = ofs => RAZONES.find(r => r.ofs === ofs)?.texto ?? ofs;
// Las gestiones las ven todos los encargados (26/12/2026), pero solo el back office (y Yojan) las responde.
const puedeResponder = f => f?.tipo !== 'gestion' || ['backoffice', 'admin'].includes(yo.rol);
let yo, extras, timer, gente = [], filas = [], abierta = null, busqueda = '', aviso = '', idsAntes = [], filtroSup = 'todos';

// extras: pestañas adicionales [{id, titulo, abrir()}] (Yojan agrega "Registros").
export function iniciar(perfil, pestanasExtra = []) {
  yo = perfil; extras = pestanasExtra; abierta = null; busqueda = ''; aviso = ''; idsAntes = [];
  porAutorizar();
}

export function pestanas(activa) {
  const todas = [{ id: 'cola', titulo: 'Por autorizar' }, { id: 'hist', titulo: '¿Quién autorizó?' }, ...extras];
  return `<div class="pestanas" id="tabs">${todas.map(t => `<button data-tab="${t.id}" class="${t.id === activa ? 'on' : ''}">${esc(t.titulo)}</button>`).join('')}
    <button data-tab="salir">Salir</button></div>`;
}
export function conectarPestanas(app) {
  app.querySelector('#tabs').onclick = ev => {
    const id = ev.target.dataset?.tab; if (!id) return;
    clearInterval(timer);
    if (id === 'cola') return porAutorizar();
    if (id === 'hist') return historial();
    if (id === 'salir') return salirYVolver();
    extras.find(x => x.id === id)?.abrir();
  };
}
export const volverACola = () => porAutorizar();

async function cargarGente() {
  let { data, error } = await sb.from('personas').select('id,nombre,rol,supervisor_nombre');
  // Si la base aún no tiene el supervisor en "personas", seguir sin él (se ve "—").
  if (error) ({ data } = await sb.from('personas').select('id,nombre,rol'));
  gente = data ?? [];
}
const persona = id => gente.find(p => p.id === id);

async function cargarCola() {
  const data = await traerTodas((a, b) => sb.from('solicitudes')
    .select('id,tipo,tecnico_id,cuenta,orden,motivo,detalle,foto_path,soporte_path,soporte_tipo,revisando_por,revisando_desde,creado_en')
    .eq('estado', 'pendiente').order('creado_en').order('id').range(a, b));
  if (data.some(s => !persona(s.tecnico_id) || (s.revisando_por && !persona(s.revisando_por)))) await cargarGente();
  const nuevas = data.map(s => ({ ...s, tecnico: persona(s.tecnico_id)?.nombre ?? '—', supervisor: persona(s.tecnico_id)?.supervisor_nombre ?? null,
    revisando_nombre: persona(s.revisando_por)?.nombre }));
  const salieron = respondidasDesde(idsAntes, nuevas).filter(id => id !== abierta?.id);
  if (idsAntes.length && salieron.length) {
    const { data: r } = await sb.from('solicitudes').select('orden,estado,respondido_por').in('id', salieron);
    const otra = r?.find(x => x.respondido_por !== yo.id);
    if (otra) {
      const p = persona(otra.respondido_por);
      aviso = `${p?.nombre ?? 'Otro encargado'} (${(ROL[p?.rol] ?? '').toLowerCase()}) ${otra.estado === 'autorizada' ? 'autorizó' : 'rechazó'} la orden ${otra.orden}. Ya salió de tu lista.`;
    }
  }
  idsAntes = nuevas.map(f => f.id);
  filas = ordenarCola(nuevas, new Date(), yo.id);
}

async function porAutorizar() {
  clearInterval(timer);
  const app = pintar(`${cabecera({ sub: `${yo.nombre} · ${ROL[yo.rol]}`, titulo: 'Por autorizar',
      extra: '<div class="sub">Las ven todos los encargados. Vale la primera respuesta.</div>' })}
    <div class="cuerpo">${pestanas('cola')}
      <input type="search" id="q" placeholder="Buscar orden, cuenta o técnico" value="${esc(busqueda)}">
      <div id="aviso"></div><div id="lista" class="cuerpo tablero" style="padding:0"><p class="vacio">Cargando…</p></div></div>`);
  conectarPestanas(app);
  app.querySelector('#q').oninput = ev => { busqueda = ev.target.value; pintarCola(); };
  try { await cargarGente(); await cargarCola(); pintarCola(); }
  catch (e) { app.querySelector('#lista').innerHTML = `<div class="aviso rojo">${esc(mensajeError(e))}</div>`; }
  timer = setInterval(async () => { try { await cargarCola(); pintarCola(); } catch { /* reintenta */ } }, 15000);
}

function pintarCola() {
  const lista = document.getElementById('lista'); if (!lista) return;
  const h1 = document.querySelector('.cab h1'); if (h1) h1.textContent = `Por autorizar (${filas.length})`;
  document.getElementById('aviso').innerHTML = aviso ? `<div class="aviso verde">✓ ${esc(aviso)}</div>` : '';
  const vis = filtrar(filas, busqueda);
  const nombres = [...new Set(vis.map(f => f.supervisor || 'Sin supervisor'))];
  const mio = yo.rol === 'supervisor' ? emparejarSupervisor(yo.nombre, nombres) : null;
  const grupos = agruparPorSupervisor(vis, mio);
  if (filtroSup !== 'todos' && !grupos.some(g => g.supervisor === filtroSup)) filtroSup = 'todos';
  const tarjeta = f => f.id === abierta?.id ? detalle(f) : `
    <div class="tarjeta mini" data-abrir="${f.id}" role="button" tabindex="0"><div class="entre">
      <div><div class="tit">Orden ${esc(f.orden)}${f.tipo === 'gestion' ? ' <span class="chip pend">Gestión</span>' : ''}</div>
        <div class="meta">${esc(f.tecnico)} · ${hace(f.creado_en)}</div><div class="meta">Supervisor: ${esc(f.supervisor ?? '—')}</div></div>
      ${f.revisa ? `<span class="chip pend">La revisa ${esc(f.revisa)}</span>` : ''}</div></div>`;
  const chips = grupos.length > 1 ? `<div class="pestanas filtro-sup">${[['todos', `Todos (${vis.length})`], ...grupos.map(g => [g.supervisor, `${g.supervisor} (${g.filas.length})`])]
    .map(([k, t]) => `<button data-sup="${esc(k)}" class="${k === filtroSup ? 'on' : ''}">${esc(t)}</button>`).join('')}</div>` : '';
  // La cola se repinta cada 15 s: cada columna conserva hasta dónde se había bajado.
  const bajado = new Map([...lista.querySelectorAll('[data-grupo]')].map(g => [g.dataset.grupo, g.querySelector('.grupo-lista').scrollTop]));
  // ...y el comentario que se está escribiendo en la solicitud abierta no se pierde (ni el cursor).
  const caja = document.getElementById('coment');
  const escribiendo = caja && document.activeElement === caja ? [caja.selectionStart, caja.selectionEnd] : null;
  if (caja && abierta) abierta.coment = caja.value;
  lista.innerHTML = vis.length ? chips + grupos.filter(g => filtroSup === 'todos' || g.supervisor === filtroSup).map(g => `
      <section class="grupo" data-grupo="${esc(g.supervisor)}"><h2 class="grupo-sup">${esc(g.supervisor)} <span>· ${g.filas.length}</span></h2>
        <div class="grupo-lista">${g.filas.map(tarjeta).join('')}</div></section>`).join('')
    : `<p class="vacio">${busqueda ? 'No hay pendientes con esa búsqueda.' : 'No hay solicitudes pendientes.'}</p>`;
  lista.querySelectorAll('[data-grupo]').forEach(g => { g.querySelector('.grupo-lista').scrollTop = bajado.get(g.dataset.grupo) ?? 0; });
  const nueva = document.getElementById('coment');
  if (nueva && abierta) {
    nueva.value = abierta.coment ?? '';
    nueva.oninput = () => { abierta.coment = nueva.value; };
    if (escribiendo) { nueva.focus({ preventScroll: true }); nueva.setSelectionRange(...escribiendo); }
  }
  lista.onclick = async ev => {
    const c = ev.target.closest('[data-sup]'); if (c) { filtroSup = c.dataset.sup; return pintarCola(); }
    const t = ev.target.closest('[data-abrir]'); if (t) return abrir(Number(t.dataset.abrir));
    if (ev.target.closest('[data-cerrar]')) return cerrar();
    const b = ev.target.closest('[data-resp]'); if (b) return responder(b.dataset.resp === 'si');
  };
}

function detalle(f) {
  const g = f.tipo === 'gestion';
  const ver = abierta.soloVer;
  const soporte = g ? '' : f.soporte_tipo === 'audio'
    ? `<a href="${esc(abierta.soporteUrl ?? '#')}" target="_blank" rel="noopener">▶ Escuchar grabación</a>`
    : `<a href="${esc(abierta.soporteUrl ?? '#')}" target="_blank" rel="noopener" style="background-image:url(${esc(abierta.soporteUrl ?? '')})">Captura WhatsApp</a>`;
  return `<div class="tarjeta activa">
    <button class="btn plano volver-lista" data-cerrar>‹ Volver a la lista</button>
    <div class="entre"><div><div class="tit">Orden ${esc(f.orden)}${g ? ' <span class="chip pend">Gestión</span>' : ''}</div><div class="meta">${esc(f.tecnico)} · ${hace(f.creado_en)}</div></div>
      ${ver ? (f.revisa ? `<span class="chip pend">La revisa ${esc(f.revisa)}</span>` : '<span class="chip pend">Solo lectura</span>') : '<span class="chip no">La estás revisando</span>'}</div>
    <div class="fila2" style="font-size:13px"><div><div class="meta">Cuenta</div><b>${esc(f.cuenta)}</b></div>
      <div><div class="meta">Motivo</div><b>${esc(textoRazon(f.motivo))}</b></div></div>
    ${f.detalle ? `<div>"${esc(f.detalle)}"</div>` : ''}
    <div class="fotos"><a href="${esc(abierta.fotoUrl ?? '#')}" target="_blank" rel="noopener" style="background-image:url(${esc(abierta.fotoUrl ?? '')})">Foto de la fachada</a>${soporte}</div>
    ${ver ? `<div class="meta">Supervisor: ${esc(f.supervisor ?? '—')}</div>
    <div class="aviso amar">La gestiona el back office: llama al cliente y decide si el técnico realiza la instalación o se autoriza la razón. Cuando responda, lo verás en "¿Quién autorizó?".</div></div>` : `
    ${g ? '<div class="aviso amar">Contacta al cliente. Si atiende, el técnico debe realizar la instalación; si no, autoriza la razón.</div>' : ''}
    <input id="coment" placeholder="${g ? 'Comentario (opcional)' : 'Comentario (obligatorio si rechazas)'}">
    <p class="err" id="e"></p>
    <div class="fila2">${g
      ? '<button class="btn sec" data-resp="no">Cliente atiende · realizar instalación</button><button class="btn ok" data-resp="si">Autorizar razón</button>'
      : '<button class="btn sec" data-resp="no">Rechazar</button><button class="btn ok" data-resp="si">Autorizar</button>'}</div></div>`}`;
}

// Cierra la solicitud abierta sin responder y la deja libre para los demás.
async function cerrar() {
  const id = abierta?.soloVer ? null : abierta?.id; abierta = null; pintarCola();
  if (id) { await sb.rpc('soltar', { p_id: id }); try { await cargarCola(); pintarCola(); } catch { /* reintenta */ } }
}

async function abrir(id) {
  if (abierta && abierta.id !== id && !abierta.soloVer) sb.rpc('soltar', { p_id: abierta.id });
  aviso = '';
  const f0 = filas.find(x => x.id === id);
  if (f0 && !puedeResponder(f0)) {  // solo de lectura: no se toma (no bloquea al back office)
    abierta = { id, soloVer: true }; pintarCola();
    const { data } = await sb.storage.from('soportes').createSignedUrl(f0.foto_path, 600);
    if (abierta?.id === id) { abierta.fotoUrl = data?.signedUrl; pintarCola(); }
    return;
  }
  const { data: r, error } = await sb.rpc('tomar', { p_id: id });
  if (error) { aviso = ''; alertar(mensajeError(error)); return; }
  if (!r.ok) {
    await cargarCola(); abierta = null; pintarCola();
    alertar(r.estado !== 'pendiente' ? `Ya la respondió ${r.respondido_por_nombre}.` : `La está revisando ${r.revisando_por_nombre}.`);
    return;
  }
  const f = filas.find(x => x.id === id);
  abierta = { id };
  pintarCola();
  const firmar = async p => (await sb.storage.from('soportes').createSignedUrl(p, 600)).data?.signedUrl;
  [abierta.fotoUrl, abierta.soporteUrl] = await Promise.all([firmar(f.foto_path), f.soporte_path ? firmar(f.soporte_path) : null]);
  if (abierta?.id === id) pintarCola();
}

async function responder(autorizar) {
  const coment = document.getElementById('coment')?.value ?? '';
  const e = document.getElementById('e');
  const actual = filas.find(x => x.id === abierta.id);
  if (!autorizar && !coment.trim() && actual?.tipo !== 'gestion') { e.textContent = 'Escribe por qué la rechazas.'; return; }
  document.querySelectorAll('[data-resp]').forEach(b => { b.disabled = true; });
  const { data: r, error } = await sb.rpc('responder', { p_id: abierta.id, p_autorizar: autorizar, p_comentario: coment });
  if (error) { e.textContent = mensajeError(error); document.querySelectorAll('[data-resp]').forEach(b => { b.disabled = false; }); return; }
  const f = filas.find(x => x.id === abierta.id);
  aviso = !r.ok ? `Ya la respondió ${r.respondido_por_nombre}.`
    : f?.tipo === 'gestion' ? (autorizar ? `Autorizaste la razón de la orden ${f?.orden}.` : `Orden ${f?.orden}: el técnico debe realizar la instalación.`)
    : `${autorizar ? 'Autorizaste' : 'Rechazaste'} la orden ${f?.orden}.`;
  idsAntes = idsAntes.filter(id => id !== abierta.id);
  abierta = null;
  await cargarCola(); pintarCola();
}

function alertar(txt) { aviso = txt; const a = document.getElementById('aviso'); if (a) a.innerHTML = `<div class="aviso amar">${esc(txt)}</div>`; aviso = ''; }

// ---- Historial "¿Quién autorizó?" ----
let filtroHist = 'hoy', textoHist = '', filtroSupHist = 'todos';

async function historial() {
  clearInterval(timer);
  const app = pintar(`${cabecera({ sub: 'Historial de razones', titulo: '¿Quién autorizó?' })}
    <div class="cuerpo">${pestanas('hist')}
      <input type="search" id="q" placeholder="Buscar por orden, cuenta o técnico" value="${esc(textoHist)}">
      <div class="pestanas" id="filt">${[['hoy', 'Hoy'], ['aut', 'Total autorizadas'], ['sin', 'Razonadas en OFS']]
        .map(([k, t]) => `<button data-f="${k}" class="${k === filtroHist ? 'on' : ''}">${t}</button>`).join('')}</div>
      <div id="lista" class="cuerpo tablero" style="padding:0"><p class="vacio">Cargando…</p></div></div>`);
  conectarPestanas(app);
  app.querySelector('#filt').onclick = ev => { if (ev.target.dataset.f) { filtroHist = ev.target.dataset.f; historial(); } };
  let datos = [];
  const pintarH = () => {
    const vis = filtrar(datos, textoHist);
    const lista = app.querySelector('#lista');
    if (filtroHist === 'sin') return pintarSinAutorizar(lista, datos);
    if (!vis.length) { lista.innerHTML = '<p class="vacio">Sin resultados.</p>'; return; }
    if (filtroHist === 'sin') return pintarSinAutorizar(lista, datos);
    // Agrupado por el supervisor del técnico (no por quien autorizó).
    const mio = yo.rol === 'supervisor' ? emparejarSupervisor(yo.nombre, [...new Set(vis.map(f => f.supervisor || 'Sin supervisor'))]) : null;
    const grupos = agruparPorSupervisor(vis, mio);
    if (filtroSupHist !== 'todos' && !grupos.some(g => g.supervisor === filtroSupHist)) filtroSupHist = 'todos';
    const chips = grupos.length > 1 ? `<div class="pestanas filtro-sup">${[['todos', `Todos (${vis.length})`], ...grupos.map(g => [g.supervisor, `${g.supervisor} (${g.filas.length})`])]
      .map(([k, t]) => `<button data-sup="${esc(k)}" class="${k === filtroSupHist ? 'on' : ''}">${esc(t)}</button>`).join('')}</div>` : '';
    const pinta = filtroHist === 'aut' ? s => tarjetaHist(s, fechaCorta(s.respondido_en)) : s => tarjetaHist(s, hace(s.creado_en));
    const total = filtroHist === 'aut' ? `<p class="meta" style="grid-column:1/-1;margin:0">${vis.length} autorizadas${textoHist ? ' con esa búsqueda' : ' en total'}</p>` : '';
    lista.innerHTML = total + chips + grupos.filter(g => filtroSupHist === 'todos' || g.supervisor === filtroSupHist).map(g => `
      <section class="grupo" data-grupo="${esc(g.supervisor)}"><h2 class="grupo-sup">${esc(g.supervisor)} <span>· ${g.filas.length}</span></h2>
        <div class="grupo-lista">${g.filas.map(pinta).join('')}</div></section>`).join('');
  };
  app.querySelector('#q').oninput = ev => { textoHist = ev.target.value; pintarH(); };
  app.querySelector('#lista').onclick = ev => {
    const c = ev.target.closest('[data-sup]'); if (c) { filtroSupHist = c.dataset.sup; return pintarH(); }
    const b = ev.target.closest('[data-evidencia]'); if (!b) return;
    const s = datos.find(x => String(x.id) === b.dataset.evidencia); if (s) verEvidencia(b, s);
  };
  try {
    await cargarGente();
    if (filtroHist === 'sin') {
      const leer = campos => traerTodas((a, b) => sb.from('sin_autorizacion').select(campos)
        .order('fecha', { ascending: false }).order('id').range(a, b));
      const data = await leer('id,fecha,orden,tecnico,motivo_ofs,motivo_app,tipo,respondio,supervisor')
        .catch(() => leer('id,fecha,orden,tecnico,motivo_ofs,motivo_app,tipo,respondio'))
        .catch(() => leer('id,fecha,orden,tecnico,motivo_ofs,motivo_app,tipo'))
        .catch(() => { throw new Error('El cruce con OFS todavía no tiene datos.'); });
      datos = data.map(d => ({ ...d, sinAut: true, cuenta: d.cuenta ?? '' }));
    } else {
      const campos = 'id,tipo,tecnico_id,cuenta,orden,motivo,estado,respondido_por,respondido_en,comentario,creado_en,foto_path,soporte_path,soporte_tipo';
      const desde = new Date(); desde.setHours(0, 0, 0, 0);
      const data = await traerTodas((a, b) => {
        const q = sb.from('solicitudes').select(campos);
        return (filtroHist === 'aut' ? q.eq('estado', 'autorizada').order('respondido_en', { ascending: false })
          : q.gte('creado_en', desde.toISOString()).order('creado_en', { ascending: false })).order('id').range(a, b);
      });
      datos = data.map(s => ({ ...s, tecnico: persona(s.tecnico_id)?.nombre ?? '—', supervisor: persona(s.tecnico_id)?.supervisor_nombre ?? null }));
    }
    pintarH();
  } catch (e) { app.querySelector('#lista').innerHTML = `<div class="aviso amar">${esc(mensajeError(e))}</div>`; }
}

// "Razonadas en OFS": resumen y descarga en Excel con todas las órdenes razonadas (sin lista en pantalla).
function pintarSinAutorizar(lista, filas) {
  const r = resumenSinAutorizar(filas);
  document.getElementById('q').style.display = 'none';
  if (!r.total) { lista.innerHTML = '<p class="vacio">El cruce con OFS todavía no tiene órdenes razonadas.</p>'; return; }
  lista.innerHTML = `<div class="tarjeta" style="grid-column:1/-1;max-width:760px">
      <div class="tit">${r.total} órdenes razonadas en OFS</div>
      <div class="meta">Del ${esc(r.desde)} al ${esc(r.hasta)} · cruce diario de OFS contra la app</div>
      <div>· Autorizadas en la app: <b>${r.autorizadas}</b></div>
      <div>· Razonadas sin autorización: <b>${r.sin}</b></div>
      <div>· Rechazadas en la app y razonadas igual: <b>${r.rechazada}</b></div>
      <div>· Razón distinta a la autorizada: <b>${r.distinta}</b></div>
      <button class="btn ok" id="excel">Descargar Excel</button></div>`;
  lista.querySelector('#excel').onclick = async ev => {
    const b = ev.target; b.disabled = true; b.textContent = 'Preparando…';
    try {
      const hoy = new Date().toLocaleDateString('en-CA', { timeZone: 'America/Bogota' });
      await descargarExcel(tablaSinAutorizar(filas), `Razonadas en OFS ${hoy}.xlsx`);
      b.textContent = 'Descargar Excel';
    } catch (e) { b.textContent = 'No se pudo descargar: ' + mensajeError(e); }
    b.disabled = false;
  };
}

const fechaCorta = iso => iso ? new Date(iso).toLocaleDateString('es-CO', { timeZone: 'America/Bogota', day: '2-digit', month: '2-digit', year: 'numeric' }) : '';

// Tarjeta pequeña del historial. El supervisor no se repite: ya es el título de la columna.
function tarjetaHist(s, cuando) {
  const p = persona(s.respondido_por);
  const g = s.tipo === 'gestion';
  const chip = s.estado === 'autorizada' ? '<span class="chip ok">Autorizada</span>' : s.estado === 'rechazada' ? `<span class="chip no">${g ? 'Cliente atiende' : 'Rechazada'}</span>` : '<span class="chip pend">Pendiente</span>';
  return `<div class="tarjeta compacta mini"><div class="entre"><div class="tit">Orden ${esc(s.orden)}${g ? ' <span class="chip pend">Gestión</span>' : ''}</div>${chip}</div>
    <div class="razon">${esc(textoRazon(s.motivo))}</div>
    <div class="meta">${esc(s.tecnico)} · Cta. ${esc(s.cuenta)} · <span class="junto">${esc(cuando)}</span></div>
    ${s.comentario ? `<div class="meta">"${esc(s.comentario)}"</div>` : ''}
    <div class="entre pie-mini"><div class="meta">${s.estado === 'pendiente' ? 'Sin responder' : `${s.estado === 'autorizada' ? 'Autorizó' : 'Rechazó'}: <b>${esc(p?.nombre ?? '—')}</b> (${esc(ROL[p?.rol] ?? '')}) · <span class="junto">${hace(s.respondido_en)}</span>`}</div>
    ${s.estado === 'autorizada' ? `<button class="btn plano" data-evidencia="${s.id}">Ver evidencia</button>` : ''}</div>
    ${s.estado === 'autorizada' ? `<div data-caja-evidencia="${s.id}"></div>` : ''}</div>`;
}

// Evidencia de una razón autorizada: enlaces temporales (10 min). Los archivos se guardan 60 días.
async function verEvidencia(boton, s) {
  const caja = document.querySelector(`[data-caja-evidencia="${s.id}"]`);
  if (caja.innerHTML) { caja.innerHTML = ''; boton.textContent = 'Ver evidencia'; return; }
  boton.textContent = 'Cargando…';
  const firmar = async p => {
    if (!p) return null;
    const { data, error } = await sb.storage.from('soportes').createSignedUrl(p, 600);
    return error ? null : data?.signedUrl;
  };
  const [foto, soporte] = await Promise.all([firmar(s.foto_path), firmar(s.soporte_path)]);
  boton.textContent = 'Ocultar evidencia';
  if (!foto && !soporte) {
    caja.innerHTML = '<div class="aviso amar">La evidencia ya no está guardada (las fotos y grabaciones se borran a los 60 días).</div>';
    return;
  }
  const enlace = (url, txt, img) => url
    ? `<a href="${esc(url)}" target="_blank" rel="noopener" ${img ? `style="background-image:url(${esc(url)})"` : ''}>${txt}</a>`
    : `<div>${txt}: no disponible</div>`;
  caja.innerHTML = `<div class="fotos">${enlace(foto, 'Foto de la fachada', true)}${s.soporte_path
    ? enlace(soporte, s.soporte_tipo === 'audio' ? '▶ Escuchar grabación' : 'Captura WhatsApp', s.soporte_tipo !== 'audio') : ''}</div>`;
  // En computador la columna se abre a todo el ancho: que no se pierda de vista la tarjeta.
  caja.closest('.tarjeta').scrollIntoView({ block: 'nearest' });
}
