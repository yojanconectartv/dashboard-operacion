// Pantallas del técnico: mis solicitudes, nueva solicitud y escoger razón.
import { sb } from './sesion.js?v=20261226b';
import { cabecera, pintar, esc, mensajeError } from './ui.js?v=20261226b';
import { validarSolicitud, limpiarOrden, hace } from './logica.js?v=20261226b';
import { RAZONES, razonesDisponibles } from './razones.js?v=20261226b';
import { reducirImagen, tipoSoporte, mimeAudio } from './imagen.js?v=20261226b';
import { salirYVolver } from './app.js?v=20261226b';

let yo, borrador, timer;
const ROL_TXT = { tecnico: 'técnico', supervisor: 'supervisor', interventor: 'interventor', backoffice: 'back office', admin: 'administrador' };
const textoRazon = ofs => RAZONES.find(r => r.ofs === ofs)?.texto ?? ofs;
const nuevoBorrador = (tipo = 'razon') => ({ tipo, cuenta: '', orden: '', motivo: '', detalle: '', foto: null, soporte: null, fotoUrl: '' });

export function iniciar(perfil) { yo = perfil; borrador = nuevoBorrador(); misSolicitudes(); }

async function misSolicitudes() {
  clearInterval(timer);
  const app = pintar(`${cabecera({ sub: `${yo.nombre} · Técnico`, titulo: 'Mis solicitudes' })}
    <div class="cuerpo"><button class="btn pri" id="nueva">+ Nueva solicitud</button><div id="lista" class="cuerpo" style="padding:0"><p class="vacio">Cargando…</p></div></div>
    <div class="pie"><button class="btn plano" id="salir">Salir</button></div>`);
  app.querySelector('#nueva').onclick = () => elegirTipo();
  app.querySelector('#salir').onclick = () => { clearInterval(timer); salirYVolver(); };
  const cargar = async () => {
    const [{ data, error }, { data: gente }] = await Promise.all([
      sb.from('solicitudes').select('id,tipo,orden,cuenta,motivo,estado,respondido_por,respondido_en,comentario,creado_en')
        .eq('tecnico_id', yo.id).order('creado_en', { ascending: false }).limit(30),
      sb.from('personas').select('id,nombre,rol'),
    ]);
    const cont = document.getElementById('lista'); if (!cont) return;
    if (error) { cont.innerHTML = `<div class="aviso rojo">${esc(mensajeError(error))}</div>`; return; }
    const quien = id => gente?.find(p => p.id === id);
    cont.innerHTML = data.length ? data.map(s => {
      const p = quien(s.respondido_por);
      const g = s.tipo === 'gestion';
      const chip = s.estado === 'autorizada' ? '<span class="chip ok">Autorizada</span>'
        : s.estado === 'rechazada' ? `<span class="chip no">${g ? 'Realiza la instalación' : 'Rechazada'}</span>` : '<span class="chip pend">Pendiente</span>';
      const linea = s.estado === 'pendiente' ? (g ? 'Esperando la gestión del back office' : 'Esperando a un encargado')
        : `${s.estado === 'autorizada' ? 'Autorizó' : g ? 'Gestionó' : 'Rechazó'}: ${esc(p?.nombre ?? '—')} (${esc(ROL_TXT[p?.rol] ?? p?.rol ?? '')}) · ${hace(s.respondido_en)}`;
      return `<div class="tarjeta mini"><div class="entre"><div class="tit">Orden ${esc(s.orden)}${g ? ' <span class="chip pend" style="margin-left:6px">Gestión</span>' : ''}</div>${chip}</div>
        <div class="meta">Cuenta ${esc(s.cuenta)} · ${hace(s.creado_en)}</div><div class="razon">${esc(textoRazon(s.motivo))}</div>
        <div class="meta">${linea}</div>${s.comentario ? `<div class="aviso rojo">${esc(s.comentario)}</div>` : ''}</div>`;
    }).join('') : '<p class="vacio">Aún no has enviado solicitudes.</p>';
  };
  await cargar();
  timer = setInterval(cargar, 30000);
}

function elegirTipo() {
  clearInterval(timer);
  const app = pintar(`${cabecera({ sub: `${yo.nombre} · Técnico`, titulo: 'Nueva solicitud', volver: true })}
    <div class="cuerpo">
      <button class="tarjeta opcion" data-tipo="razon"><div class="tit">Razonar</div>
        <div class="meta">Tienes la foto de la fachada y la captura de WhatsApp o la grabación de la llamada. La revisa cualquier encargado.</div></button>
      <button class="tarjeta opcion" data-tipo="gestion"><div class="tit">Pedir gestión al back office</div>
        <div class="meta">No tienes captura ni grabación. Solo subes la foto de la fachada y el back office contacta al cliente.</div></button>
    </div>`);
  app.querySelector('[data-volver]').onclick = () => misSolicitudes();
  app.querySelectorAll('[data-tipo]').forEach(b => { b.onclick = () => {
    if (borrador.tipo !== b.dataset.tipo) borrador = { ...borrador, tipo: b.dataset.tipo, soporte: null };
    nueva();
  }; });
}

function nueva() {
  clearInterval(timer);
  const b = borrador;
  const g = b.tipo === 'gestion';
  const app = pintar(`${cabecera({ sub: `${yo.nombre} · Técnico`, titulo: g ? 'Pedir gestión' : 'Solicitar razón No Done', volver: true })}
    <form class="cuerpo" id="f">
      <div class="fila2">
        <label>Cuenta<input name="cuenta" inputmode="numeric" value="${esc(b.cuenta)}" required></label>
        <label>Orden<input name="orden" inputmode="numeric" value="${esc(b.orden)}" required></label>
      </div>
      <label><span>Motivo <span class="nota">(lista de OFS)</span></span>
        <button type="button" class="btn sec" id="razon" style="color:var(--osc);text-align:left;padding:0 12px;font-weight:400">${b.motivo ? esc(textoRazon(b.motivo)) : 'Escoge la razón…'}</button></label>
      <label>Detalle<textarea name="detalle" maxlength="500" placeholder="Qué pasó con el cliente">${esc(b.detalle)}</textarea></label>
      <div style="font-size:14px;font-weight:600">${g ? 'Soporte' : 'Soportes'} <span class="nota" style="font-weight:400;color:var(--gris)">(obligatorio${g ? '' : 's'})</span></div>
      <div class="soportes">
        <label class="soporte ${b.foto ? 'listo' : ''}" style="${b.fotoUrl ? `background-image:linear-gradient(transparent 40%,rgba(255,255,255,.9)),url(${b.fotoUrl})` : ''}">
          <input type="file" accept="image/*" capture="environment" id="foto">
          <span>Foto de la fachada</span><span class="est">${b.foto ? '✓ Cargada' : 'Toca para tomarla'}</span></label>
        ${g ? '' : `<label class="soporte ${b.soporte ? 'listo' : ''}">
          <input type="file" accept="image/*,audio/*,.opus,.m4a,.ogg,.mp3,.aac,.amr" id="sop">
          <span>Captura de WhatsApp o grabación</span><span class="est">${b.soporte ? `✓ ${b.soporte.tipo === 'audio' ? 'Grabación' : 'Captura'} cargada` : 'Toca para adjuntar'}</span></label>`}
      </div>
      <div class="aviso amar">${g
        ? 'El back office contactará al cliente. Si el cliente atiende, debes realizar la instalación; si no, el back office autoriza la razón.'
        : 'Sin estos soportes no se autoriza la razón. En ese caso solo se puede pedir gestión por parte de las back office.'}</div>
      <p class="err" id="e"></p>
    </form>
    <div class="pie"><button class="btn pri" id="enviar">${g ? 'Enviar a gestión' : 'Enviar para autorización'}</button><span id="falta"></span></div>`);
  const f = app.querySelector('#f');
  const guardarCampos = () => { const d = new FormData(f); b.cuenta = d.get('cuenta'); b.orden = d.get('orden'); b.detalle = d.get('detalle'); };
  const revisar = () => {
    guardarCampos();
    const errores = validarSolicitud(b);
    app.querySelector('#enviar').disabled = errores.length > 0;
    app.querySelector('#falta').textContent = errores[0] ?? '';
  };
  f.oninput = revisar; revisar();
  app.querySelector('[data-volver]').onclick = () => { guardarCampos(); elegirTipo(); };
  app.querySelector('#razon').onclick = () => { guardarCampos(); escogerRazon(); };
  app.querySelector('#foto').onchange = async ev => {
    const file = ev.target.files[0]; if (!file) return;
    app.querySelector('#e').textContent = 'Preparando foto…';
    try { b.foto = await reducirImagen(file); b.fotoUrl = URL.createObjectURL(b.foto); guardarCampos(); nueva(); }
    catch (e) { app.querySelector('#e').textContent = mensajeError(e); }
  };
  if (!g) app.querySelector('#sop').onchange = async ev => {
    const file = ev.target.files[0]; if (!file) return;
    app.querySelector('#e').textContent = 'Preparando soporte…';
    try {
      const tipo = tipoSoporte(file);
      b.soporte = tipo === 'imagen' ? { tipo, blob: await reducirImagen(file), mime: 'image/jpeg', ext: 'jpg' }
        : { tipo, blob: file, mime: mimeAudio(file), ext: (file.name.split('.').pop() || 'audio').toLowerCase() };
      guardarCampos(); nueva();
    } catch (e) { app.querySelector('#e').textContent = mensajeError(e); }
  };
  app.querySelector('#enviar').onclick = async ev => {
    guardarCampos();
    if (validarSolicitud(b).length) return;
    const btn = ev.target; btn.disabled = true; btn.textContent = 'Enviando…';
    try { await enviar(b); borrador = nuevoBorrador(); misSolicitudes(); }
    catch (e) { app.querySelector('#e').textContent = mensajeError(e); btn.disabled = false; btn.textContent = g ? 'Enviar a gestión' : 'Enviar para autorización'; }
  };
}

async function enviar(b) {
  const orden = limpiarOrden(b.orden);
  const base = `${yo.id}/${orden}-${Date.now()}`;
  const subir = async (ruta, blob, mime) => {
    const { error } = await sb.storage.from('soportes').upload(ruta, blob, { contentType: mime, upsert: false });
    if (error) throw error;
  };
  const g = b.tipo === 'gestion';
  await subir(`${base}-fachada.jpg`, b.foto, 'image/jpeg');
  if (!g) await subir(`${base}-soporte.${b.soporte.ext}`, b.soporte.blob, b.soporte.mime);
  const { error } = await sb.from('solicitudes').insert({
    tipo: g ? 'gestion' : 'razon', cuenta: String(b.cuenta).trim(), orden, motivo: b.motivo, detalle: b.detalle?.trim() || null,
    foto_path: `${base}-fachada.jpg`, soporte_path: g ? null : `${base}-soporte.${b.soporte.ext}`, soporte_tipo: g ? null : b.soporte.tipo,
  });
  if (error) throw error;
}

async function escogerRazon() {
  const { data } = await sb.from('razones').select('ofs').eq('activa', true);
  const disponibles = razonesDisponibles(data);
  const pintarLista = filtro => disponibles
    .filter(r => r.texto.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '')
      .includes(filtro.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '')))
    .map(r => `<button type="button" data-ofs="${esc(r.ofs)}" class="${r.ofs === borrador.motivo ? 'sel' : ''}"><span class="radio"></span><span>${esc(r.texto)}</span></button>`).join('');
  const app = pintar(`${cabecera({ sub: 'Las mismas razones No Done de OFS', titulo: 'Escoge la razón', volver: true })}
    <div class="cuerpo"><input type="search" id="q" placeholder="Buscar razón"><div class="lista" id="l">${pintarLista('')}</div></div>`);
  app.querySelector('[data-volver]').onclick = () => nueva();
  app.querySelector('#q').oninput = ev => { app.querySelector('#l').innerHTML = pintarLista(ev.target.value); };
  app.querySelector('#l').onclick = ev => {
    const btn = ev.target.closest('button[data-ofs]'); if (!btn) return;
    borrador.motivo = btn.dataset.ofs; nueva();
  };
}
