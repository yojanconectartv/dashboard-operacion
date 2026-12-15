// Pantalla de Yojan: aprobar registros, cambiar rol, desactivar y cambiar contraseña.
// Yojan también usa las pantallas de encargado (pestaña extra "Registros").
import { sb } from './sesion.js';
import { cabecera, pintar, esc, mensajeError } from './ui.js';
import { hace } from './logica.js';
import * as encargado from './encargado.js';

const ROLES = [['tecnico', 'Técnico'], ['supervisor', 'Supervisor'], ['interventor', 'Interventor'], ['backoffice', 'Back office']];
const nombreRol = r => (ROLES.find(x => x[0] === r) ?? [r, 'Administrador'])[1];
let yo, vista = 'pend';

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
    <div class="cuerpo"><div class="pestanas" id="tabs"><button data-t="cola">Por autorizar</button><button class="on">Registros</button></div>
      <div class="pestanas" id="vis"></div><div id="lista" class="cuerpo" style="padding:0"><p class="vacio">Cargando…</p></div></div>`);
  app.querySelector('#tabs').onclick = ev => { if (ev.target.dataset.t === 'cola') encargado.volverACola(); };
  const { data, error } = await sb.from('usuarios')
    .select('id,cedula,nombre,celular,rol,estado,supervisor_id,creado_en').neq('id', yo.id).order('creado_en', { ascending: false });
  if (error) { app.querySelector('#lista').innerHTML = `<div class="aviso rojo">${esc(mensajeError(error))}</div>`; return; }
  const nombre = id => data.find(u => u.id === id)?.nombre;
  const pend = data.filter(u => u.estado === 'pendiente');
  const act = data.filter(u => u.estado === 'activo');
  const otros = data.filter(u => u.estado === 'rechazado' || u.estado === 'inactivo');
  app.querySelector('#vis').innerHTML = [['pend', `Pendientes (${pend.length})`], ['act', `Activos (${act.length})`], ['otros', `Inactivos (${otros.length})`]]
    .map(([k, t]) => `<button data-v="${k}" class="${k === vista ? 'on' : ''}">${t}</button>`).join('');
  app.querySelector('#vis').onclick = ev => { if (ev.target.dataset.v) { vista = ev.target.dataset.v; registros(); } };
  const lista = { pend, act, otros }[vista];
  app.querySelector('#lista').innerHTML = lista.length ? lista.map(u => `
    <div class="tarjeta" data-id="${u.id}">
      <div class="entre"><div class="tit">${esc(u.nombre)}</div><span class="chip ${u.estado === 'activo' ? 'ok' : u.estado === 'pendiente' ? 'pend' : 'no'}">${esc(nombreRol(u.rol))}</span></div>
      <div class="meta">C.C. ${esc(u.cedula)} · ${esc(u.celular ?? '')} · ${hace(u.creado_en)}</div>
      ${u.supervisor_id ? `<div class="meta">Supervisor: ${esc(nombre(u.supervisor_id) ?? '—')}</div>` : ''}
      <label>Rol<select data-rol>${ROLES.map(([v, t]) => `<option value="${v}" ${v === u.rol ? 'selected' : ''}>${t}</option>`).join('')}</select></label>
      <div class="fila2">${u.estado === 'activo'
        ? '<button class="btn sec" data-acc="inactivo">Desactivar</button><button class="btn ok" data-acc="activo">Guardar rol</button>'
        : u.estado === 'pendiente'
          ? '<button class="btn sec" data-acc="rechazado">Rechazar</button><button class="btn ok" data-acc="activo">Aprobar</button>'
          : '<span></span><button class="btn ok" data-acc="activo">Reactivar</button>'}</div>
      ${u.estado === 'activo' ? '<button class="btn plano" data-clave>Cambiar contraseña</button>' : ''}
      <p class="err"></p></div>`).join('') : '<p class="vacio">No hay registros aquí.</p>';
  app.querySelector('#lista').onclick = async ev => {
    const t = ev.target.closest('.tarjeta'); if (!t) return;
    const err = t.querySelector('.err');
    if (ev.target.dataset.acc) {
      const { error } = await sb.rpc('aprobar_registro', { p_usuario: t.dataset.id, p_estado: ev.target.dataset.acc, p_rol: t.querySelector('[data-rol]').value });
      if (error) { err.textContent = mensajeError(error); return; }
      registros();
    } else if ('clave' in ev.target.dataset) {
      const clave = prompt('Nueva contraseña temporal (mínimo 6). Dísela a la persona para que entre.');
      if (!clave) return;
      const { error } = await sb.rpc('cambiar_clave', { p_usuario: t.dataset.id, p_clave: clave });
      err.textContent = error ? mensajeError(error) : 'Contraseña cambiada.';
    }
  };
}
