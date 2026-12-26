// Pantalla de Yojan: aprobar registros, cambiar rol, desactivar y cambiar contraseña.
// Yojan también usa las pantallas de encargado (pestaña extra "Registros").
import { sb } from './sesion.js?v=20261226c';
import { cabecera, pintar, esc, mensajeError } from './ui.js?v=20261226c';
import { hace } from './logica.js?v=20261226c';
import * as encargado from './encargado.js?v=20261226c';
import { agruparPorSupervisor, buscarUsuarios } from './cola.js?v=20261226c';
import { filasDesdeTabla, planCambios, tablaDesdeCSV } from './supervisores.js?v=20261226c';

const ROLES = [['tecnico', 'Técnico'], ['supervisor', 'Supervisor'], ['interventor', 'Interventor'], ['backoffice', 'Back office']];
const nombreRol = r => (ROLES.find(x => x[0] === r) ?? [r, 'Administrador'])[1];
let yo, vista = 'pend', filtroSupReg = 'todos', buscaReg = '';

export function iniciar(perfil) {
  yo = perfil;
  encargado.iniciar(perfil, [{ id: 'reg', titulo: 'Registros', abrir: registros }]);
}

// Borra los soportes de más de 60 días (las solicitudes y quién autorizó se conservan).
async function purgarSoportes() {
  try {
    const { data } = await sb.rpc('soportes_vencidos');
    if (data?.length) await sb.storage.from('soportes').remove(data);
  } catch { /* se intenta la próxima vez */ }
}

async function registros() {
  purgarSoportes();
  const app = pintar(`${cabecera({ sub: `${yo.nombre} · Administrador`, titulo: 'Registros' })}
    <div class="cuerpo">${encargado.pestanas('reg')}
      <button class="btn sec" id="cambiarSup">Cambiar supervisores con archivo</button>
      <input type="search" id="qreg" placeholder="Buscar por nombre o cédula" value="${esc(buscaReg)}" autocomplete="off">
      <div class="pestanas" id="vis"></div><div id="lista" class="cuerpo tablero" style="padding:0"><p class="vacio">Cargando…</p></div>
      <button class="btn plano" id="reiniciar" style="margin-top:16px">Reiniciar la aplicación desde cero…</button></div>`);
  encargado.conectarPestanas(app);
  app.querySelector('#cambiarSup').onclick = () => cambiarSupervisores();
  app.querySelector('#reiniciar').onclick = () => reiniciar();
  const { data, error } = await sb.from('usuarios')
    .select('id,cedula,nombre,celular,rol,estado,supervisor_id,supervisor_nombre,creado_en').neq('id', yo.id).order('creado_en', { ascending: false });
  if (error) { app.querySelector('#lista').innerHTML = `<div class="aviso rojo">${esc(mensajeError(error))}</div>`; return; }
  const nombre = id => data.find(u => u.id === id)?.nombre;
  app.querySelector('#vis').onclick = ev => { if (ev.target.dataset.v) { vista = ev.target.dataset.v; pintarLista(); } };
  app.querySelector('#qreg').oninput = ev => { buscaReg = ev.target.value; pintarLista(); };
  pintarLista();

  // Con búsqueda se buscan todos los registros (pendientes, activos e inactivos); sin búsqueda, la pestaña elegida.
  function pintarLista() {
  const vistos = buscarUsuarios(data, buscaReg);
  const pend = vistos.filter(u => u.estado === 'pendiente');
  const act = vistos.filter(u => u.estado === 'activo');
  const otros = vistos.filter(u => u.estado === 'rechazado' || u.estado === 'inactivo');
  const buscando = !!buscaReg.trim();
  app.querySelector('#vis').innerHTML = [['pend', `Pendientes (${pend.length})`], ['act', `Activos (${act.length})`], ['otros', `Inactivos (${otros.length})`]]
    .map(([k, t]) => `<button data-v="${k}" class="${k === vista && !buscando ? 'on' : ''}">${t}</button>`).join('');
  const lista = buscando ? vistos : { pend, act, otros }[vista];
  // Técnicos agrupados por su supervisor; supervisores, interventores y back office en "Encargados".
  const conGrupo = lista.map(u => ({ ...u, supervisor: u.rol === 'tecnico' ? (u.supervisor_nombre ?? nombre(u.supervisor_id) ?? null) : 'Encargados' }));
  const grupos = agruparPorSupervisor(conGrupo, 'Encargados');
  if (filtroSupReg !== 'todos' && !grupos.some(g => g.supervisor === filtroSupReg)) filtroSupReg = 'todos';
  const tarjeta = u => `
    <div class="tarjeta compacta mini" data-id="${u.id}">
      <div class="entre"><div class="tit">${esc(u.nombre)}</div><span class="chip ${u.estado === 'activo' ? 'ok' : u.estado === 'pendiente' ? 'pend' : 'no'}">${esc(nombreRol(u.rol))}${u.estado === 'activo' ? '' : ` · ${u.estado === 'pendiente' ? 'Pendiente' : 'Inactivo'}`}</span></div>
      <div class="meta">${[`C.C. ${esc(u.cedula)}`, esc(u.celular ?? ''), hace(u.creado_en)].filter(Boolean).join(' · ')}</div>
      ${u.estado === 'pendiente' ? '' : '<button class="btn plano opciones" data-opciones>Opciones</button>'}
      <div class="acciones" ${u.estado === 'pendiente' ? '' : 'hidden'}>
        <label class="rol-mini">Rol<select data-rol>${ROLES.map(([v, t]) => `<option value="${v}" ${v === u.rol ? 'selected' : ''}>${t}</option>`).join('')}</select></label>
        <div class="fila2 mini">${u.estado === 'activo'
          ? '<button class="btn sec" data-acc="inactivo">Desactivar</button><button class="btn ok" data-acc="activo">Guardar rol</button>'
          : u.estado === 'pendiente'
            ? '<button class="btn sec" data-acc="rechazado">Rechazar</button><button class="btn ok" data-acc="activo">Aprobar</button>'
            : '<span></span><button class="btn ok" data-acc="activo">Reactivar</button>'}</div>
        ${u.estado === 'activo' ? `<button class="btn plano" data-clave>Cambiar contraseña</button>
          <div class="fila2" data-caja-clave style="display:none"><input type="text" data-nueva-clave placeholder="Nueva contraseña (mín. 6)" autocomplete="off">
            <button class="btn ok" data-guardar-clave>Guardar</button></div>` : ''}
      </div>
      <p class="err"></p></div>`;
  const chips = grupos.length > 1 ? `<div class="pestanas filtro-sup">${[['todos', `Todos (${lista.length})`], ...grupos.map(g => [g.supervisor, `${g.supervisor} (${g.filas.length})`])]
    .map(([k, t]) => `<button data-sup="${esc(k)}" class="${k === filtroSupReg ? 'on' : ''}">${esc(t)}</button>`).join('')}</div>` : '';
  app.querySelector('#lista').innerHTML = lista.length ? chips + grupos.filter(g => filtroSupReg === 'todos' || g.supervisor === filtroSupReg).map(g => `
      <section class="grupo"><h2 class="grupo-sup">${esc(g.supervisor)} <span>· ${g.filas.length}</span></h2>
        <div class="grupo-lista">${g.filas.map(tarjeta).join('')}</div></section>`).join('')
    : `<p class="vacio">${buscando ? 'Nadie con ese nombre o cédula.' : 'No hay registros aquí.'}</p>`;
  }
  app.querySelector('#lista').onclick = async ev => {
    const c = ev.target.closest('[data-sup]'); if (c) { filtroSupReg = c.dataset.sup; return pintarLista(); }
    const t = ev.target.closest('.tarjeta'); if (!t) return;
    if ('opciones' in ev.target.dataset) { const acc = t.querySelector('.acciones'); acc.hidden = !acc.hidden; ev.target.textContent = acc.hidden ? 'Opciones' : 'Ocultar opciones'; return; }
    const err = t.querySelector('.err'); err.style.color = '';
    if (ev.target.dataset.acc) {
      const { error } = await sb.rpc('aprobar_registro', { p_usuario: t.dataset.id, p_estado: ev.target.dataset.acc, p_rol: t.querySelector('[data-rol]').value });
      if (error) { err.textContent = mensajeError(error); return; }
      registros();
    } else if ('clave' in ev.target.dataset) {
      const caja = t.querySelector('[data-caja-clave]');
      caja.style.display = caja.style.display === 'none' ? '' : 'none';
      err.textContent = 'Escribe una contraseña temporal y dísela a la persona para que entre.';
      t.querySelector('[data-nueva-clave]').focus();
    } else if ('guardarClave' in ev.target.dataset) {
      const clave = t.querySelector('[data-nueva-clave]').value.trim();
      if (clave.length < 6) { err.textContent = 'La contraseña debe tener al menos 6 caracteres.'; return; }
      ev.target.disabled = true;
      const { error } = await sb.rpc('cambiar_clave', { p_usuario: t.dataset.id, p_clave: clave });
      ev.target.disabled = false;
      if (error) { err.textContent = mensajeError(error); return; }
      t.querySelector('[data-nueva-clave]').value = '';
      t.querySelector('[data-caja-clave]').style.display = 'none';
      err.style.color = 'var(--verde)';
      err.textContent = 'Contraseña cambiada. Ya puede entrar con la nueva.';
    }
  };
}

// ---- Cambiar supervisores desde un archivo (Excel del control de personal o CSV) ----
const MESES = ['ENERO', 'FEBRERO', 'MARZO', 'ABRIL', 'MAYO', 'JUNIO', 'JULIO', 'AGOSTO', 'SEPTIEMBRE', 'OCTUBRE', 'NOVIEMBRE', 'DICIEMBRE'];

async function leerTablas(file) {
  if (/\.csv$/i.test(file.name)) return { [file.name]: tablaDesdeCSV(await file.text()) };
  const XLSX = await import('https://cdn.jsdelivr.net/npm/xlsx@0.18.5/+esm');
  const wb = XLSX.read(await file.arrayBuffer(), { type: 'array' });
  return Object.fromEntries(wb.SheetNames.map(n => [n, XLSX.utils.sheet_to_json(wb.Sheets[n], { header: 1, raw: false, defval: '' })]));
}

function cambiarSupervisores() {
  const app = pintar(`${cabecera({ sub: `${yo.nombre} · Administrador`, titulo: 'Cambiar supervisores', volver: true })}
    <div class="cuerpo">
      <div class="aviso amar">Carga el Excel del control de personal (o un CSV) con las columnas <b>CEDULA</b> y <b>SUPERVISOR</b>. Antes de guardar te muestro qué técnicos cambian.</div>
      <label>Archivo<input type="file" id="arch" accept=".xlsx,.xls,.csv"></label>
      <label id="lhoja" style="display:none">Hoja<select id="hoja"></select></label>
      <div id="vista"></div>
    </div>`);
  app.querySelector('[data-volver]').onclick = () => registros();
  let tablas = {};
  const vista = app.querySelector('#vista');
  const calcular = async () => {
    vista.innerHTML = '<p class="vacio">Revisando…</p>';
    try {
      const filas = filasDesdeTabla(tablas[app.querySelector('#hoja').value]);
      const [{ data: tecnicos, error }, { data: sups }] = await Promise.all([
        sb.from('usuarios').select('cedula,nombre,supervisor_nombre').eq('rol', 'tecnico'),
        sb.rpc('supervisores'),
      ]);
      if (error) throw error;
      const plan = planCambios(filas, tecnicos, (sups ?? []).map(x => x.nombre));
      vista.innerHTML = `
        <div class="aviso verde">${plan.cambios.length} técnico(s) cambian de supervisor · ${plan.sinCambio} sin cambio · ${plan.noRegistrados} del archivo aún no están registrados en la app.</div>
        ${plan.noReconocidos.length ? `<div class="aviso rojo">No reconocí estos supervisores (esas filas no se tocan): ${plan.noReconocidos.map(esc).join(', ')}</div>` : ''}
        ${plan.cambios.map(c => `<div class="tarjeta"><div class="tit">${esc(c.nombre)}</div><div class="meta">${esc(c.de)} → <b>${esc(c.a)}</b></div></div>`).join('')}
        ${plan.cambios.length ? `<button class="btn ok" id="aplicar">Guardar ${plan.cambios.length} cambio(s)</button>` : ''}
        <p class="err" id="e"></p>`;
      const b = vista.querySelector('#aplicar');
      if (b) b.onclick = async () => {
        b.disabled = true; b.textContent = 'Guardando…';
        const { data: n, error: e2 } = await sb.rpc('cambiar_supervisores', { p_cambios: plan.cambios.map(c => ({ cedula: c.cedula, supervisor: c.a })) });
        if (e2) { vista.querySelector('#e').textContent = mensajeError(e2); b.disabled = false; b.textContent = 'Reintentar'; return; }
        vista.innerHTML = `<div class="aviso verde">Listo: ${n} técnico(s) quedaron con su nuevo supervisor.</div>`;
      };
    } catch (e) { vista.innerHTML = `<div class="aviso rojo">${esc(mensajeError(e))}</div>`; }
  };
  app.querySelector('#arch').onchange = async ev => {
    const file = ev.target.files[0]; if (!file) return;
    vista.innerHTML = '<p class="vacio">Leyendo archivo…</p>';
    try { tablas = await leerTablas(file); } catch (e) { vista.innerHTML = `<div class="aviso rojo">No pude leer el archivo: ${esc(mensajeError(e))}</div>`; return; }
    const validas = Object.keys(tablas).filter(n => { try { filasDesdeTabla(tablas[n]); return true; } catch { return false; } });
    if (!validas.length) { vista.innerHTML = '<div class="aviso rojo">Ninguna hoja tiene las columnas CEDULA y SUPERVISOR.</div>'; return; }
    const mes = MESES[new Date().getMonth()];
    const porDefecto = validas.find(n => n.toUpperCase().includes(mes)) ?? validas[validas.length - 1];
    const sel = app.querySelector('#hoja');
    sel.innerHTML = validas.map(n => `<option ${n === porDefecto ? 'selected' : ''}>${esc(n)}</option>`).join('');
    app.querySelector('#lhoja').style.display = validas.length > 1 ? '' : 'none';
    sel.onchange = calcular;
    calcular();
  };
}

// ---- Reiniciar la aplicación desde cero (conserva solo la cuenta de Yojan) ----
function reiniciar() {
  const app = pintar(`${cabecera({ sub: `${yo.nombre} · Administrador`, titulo: 'Reiniciar la aplicación', volver: true })}
    <div class="cuerpo">
      <div class="aviso rojo"><b>Esto no se puede deshacer.</b> Se borran todas las solicitudes, fotos, capturas y grabaciones,
        el cruce con OFS y todas las cuentas (técnicos, supervisores, interventores y back office). Solo queda tu cuenta.
        Las razones de OFS y la lista de supervisores se conservan.</div>
      <label><span>Para confirmar escribe <b>BORRAR TODO</b></span><input id="confirma" autocomplete="off"></label>
      <button class="btn pri" id="borrarTodo" disabled>Borrar todo y empezar de cero</button>
      <p class="err" id="e"></p>
    </div>`);
  app.querySelector('[data-volver]').onclick = () => registros();
  const btn = app.querySelector('#borrarTodo');
  app.querySelector('#confirma').oninput = ev => { btn.disabled = ev.target.value.trim() !== 'BORRAR TODO'; };
  btn.onclick = async () => {
    btn.disabled = true; btn.textContent = 'Borrando archivos…';
    const e = app.querySelector('#e');
    try {
      const { data: archivos, error: e1 } = await sb.rpc('soportes_todos');
      if (e1) throw e1;
      for (let i = 0; i < (archivos ?? []).length; i += 100) {
        const { error } = await sb.storage.from('soportes').remove(archivos.slice(i, i + 100));
        if (error) throw error;
      }
      btn.textContent = 'Borrando registros…';
      const { data: r, error: e2 } = await sb.rpc('reiniciar_app', { p_confirmacion: 'BORRAR TODO' });
      if (e2) throw e2;
      pintar(`${cabecera({ sub: `${yo.nombre} · Administrador`, titulo: 'Reiniciar la aplicación' })}
        <div class="cuerpo"><div class="aviso verde">La aplicación quedó en cero. Se borraron ${r.solicitudes} solicitud(es),
          ${r.archivos} archivo(s), ${r.cruces} fila(s) del cruce y ${r.cuentas} cuenta(s). Tu cuenta sigue activa.</div>
          <button class="btn pri" id="ok">Volver a Registros</button></div>`).querySelector('#ok').onclick = () => registros();
    } catch (err) {
      e.textContent = 'No se pudo terminar: ' + mensajeError(err) + ' Puedes intentarlo de nuevo.';
      btn.disabled = false; btn.textContent = 'Borrar todo y empezar de cero';
    }
  };
}
