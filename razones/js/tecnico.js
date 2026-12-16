// Pantallas del técnico: mis solicitudes, nueva solicitud y escoger razón.
import { sb } from './sesion.js?v=20261215d';
import { cabecera, pintar, esc, mensajeError } from './ui.js?v=20261215d';
import { validarSolicitud, limpiarOrden, hace } from './logica.js?v=20261215d';
import { RAZONES } from './razones.js?v=20261215d';
import { reducirImagen, tipoSoporte, mimeAudio } from './imagen.js?v=20261215d';
import { salirYVolver } from './app.js?v=20261215d';

let yo, borrador, timer;
const textoRazon = ofs => RAZONES.find(r => r.ofs === ofs)?.texto ?? ofs;
const nuevoBorrador = () => ({ cuenta: '', orden: '', motivo: '', detalle: '', foto: null, soporte: null, fotoUrl: '' });

export function iniciar(perfil) { yo = perfil; borrador = nuevoBorrador(); misSolicitudes(); }

async function misSolicitudes() {
  clearInterval(timer);
  const app = pintar(`${cabecera({ sub: `${yo.nombre} · Técnico`, titulo: 'Mis solicitudes' })}
    <div class="cuerpo"><button class="btn pri" id="nueva">+ Nueva solicitud</button><div id="lista" class="cuerpo" style="padding:0"><p class="vacio">Cargando…</p></div></div>
    <div class="pie"><button class="btn plano" id="salir">Salir</button></div>`);
  app.querySelector('#nueva').onclick = () => nueva();
  app.querySelector('#salir').onclick = () => { clearInterval(timer); salirYVolver(); };
  const cargar = async () => {
    const [{ data, error }, { data: gente }] = await Promise.all([
      sb.from('solicitudes').select('id,orden,cuenta,motivo,estado,respondido_por,respondido_en,comentario,creado_en')
        .eq('tecnico_id', yo.id).order('creado_en', { ascending: false }).limit(30),
      sb.from('personas').select('id,nombre,rol'),
    ]);
    const cont = document.getElementById('lista'); if (!cont) return;
    if (error) { cont.innerHTML = `<div class="aviso rojo">${esc(mensajeError(error))}</div>`; return; }
    const quien = id => gente?.find(p => p.id === id);
    cont.innerHTML = data.length ? data.map(s => {
      const p = quien(s.respondido_por);
      const chip = s.estado === 'autorizada' ? '<span class="chip ok">Autorizada</span>'
        : s.estado === 'rechazada' ? '<span class="chip no">Rechazada</span>' : '<span class="chip pend">Pendiente</span>';
      const linea = s.estado === 'pendiente' ? 'Esperando a un encargado'
        : `${s.estado === 'autorizada' ? 'Autorizó' : 'Rechazó'}: ${esc(p?.nombre ?? '—')} (${esc(p?.rol ?? '')}) · ${hace(s.respondido_en)}`;
      return `<div class="tarjeta"><div class="entre"><div class="tit">Orden ${esc(s.orden)}</div>${chip}</div>
        <div class="meta">Cuenta ${esc(s.cuenta)} · ${hace(s.creado_en)}</div><div>${esc(textoRazon(s.motivo))}</div>
        <div class="meta">${linea}</div>${s.comentario ? `<div class="aviso rojo">${esc(s.comentario)}</div>` : ''}</div>`;
    }).join('') : '<p class="vacio">Aún no has enviado solicitudes.</p>';
  };
  await cargar();
  timer = setInterval(cargar, 30000);
}

function nueva() {
  clearInterval(timer);
  const b = borrador;
  const app = pintar(`${cabecera({ sub: `${yo.nombre} · Técnico`, titulo: 'Solicitar razón No Done', volver: true })}
    <form class="cuerpo" id="f">
      <div class="fila2">
        <label>Cuenta<input name="cuenta" inputmode="numeric" value="${esc(b.cuenta)}" required></label>
        <label>Orden<input name="orden" inputmode="numeric" value="${esc(b.orden)}" required></label>
      </div>
      <label><span>Motivo <span class="nota">(lista de OFS)</span></span>
        <button type="button" class="btn sec" id="razon" style="color:var(--osc);text-align:left;padding:0 12px;font-weight:400">${b.motivo ? esc(textoRazon(b.motivo)) : 'Escoge la razón…'}</button></label>
      <label>Detalle<textarea name="detalle" maxlength="500" placeholder="Qué pasó con el cliente">${esc(b.detalle)}</textarea></label>
      <div style="font-size:14px;font-weight:600">Soportes <span class="nota" style="font-weight:400;color:var(--gris)">(obligatorios)</span></div>
      <div class="soportes">
        <label class="soporte ${b.foto ? 'listo' : ''}" style="${b.fotoUrl ? `background-image:linear-gradient(transparent 40%,rgba(255,255,255,.9)),url(${b.fotoUrl})` : ''}">
          <input type="file" accept="image/*" capture="environment" id="foto">
          <span>Foto de la fachada</span><span class="est">${b.foto ? '✓ Cargada' : 'Toca para tomarla'}</span></label>
        <label class="soporte ${b.soporte ? 'listo' : ''}">
          <input type="file" accept="image/*,audio/*,.opus,.m4a,.ogg,.mp3,.aac,.amr" id="sop">
          <span>Captura de WhatsApp o grabación</span><span class="est">${b.soporte ? `✓ ${b.soporte.tipo === 'audio' ? 'Grabación' : 'Captura'} cargada` : 'Toca para adjuntar'}</span></label>
      </div>
      <div class="aviso amar">Sin estos soportes no se autoriza la razón. En ese caso solo se puede pedir gestión por parte de las back office.</div>
      <p class="err" id="e"></p>
    </form>
    <div class="pie"><button class="btn pri" id="enviar">Enviar para autorización</button><span id="falta"></span></div>`);
  const f = app.querySelector('#f');
  const guardarCampos = () => { const d = new FormData(f); b.cuenta = d.get('cuenta'); b.orden = d.get('orden'); b.detalle = d.get('detalle'); };
  const revisar = () => {
    guardarCampos();
    const errores = validarSolicitud(b);
    app.querySelector('#enviar').disabled = errores.length > 0;
    app.querySelector('#falta').textContent = errores[0] ?? '';
  };
  f.oninput = revisar; revisar();
  app.querySelector('[data-volver]').onclick = () => { guardarCampos(); misSolicitudes(); };
  app.querySelector('#razon').onclick = () => { guardarCampos(); escogerRazon(); };
  app.querySelector('#foto').onchange = async ev => {
    const file = ev.target.files[0]; if (!file) return;
    app.querySelector('#e').textContent = 'Preparando foto…';
    try { b.foto = await reducirImagen(file); b.fotoUrl = URL.createObjectURL(b.foto); guardarCampos(); nueva(); }
    catch (e) { app.querySelector('#e').textContent = mensajeError(e); }
  };
  app.querySelector('#sop').onchange = async ev => {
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
    catch (e) { app.querySelector('#e').textContent = mensajeError(e); btn.disabled = false; btn.textContent = 'Enviar para autorización'; }
  };
}

async function enviar(b) {
  const orden = limpiarOrden(b.orden);
  const base = `${yo.id}/${orden}-${Date.now()}`;
  const subir = async (ruta, blob, mime) => {
    const { error } = await sb.storage.from('soportes').upload(ruta, blob, { contentType: mime, upsert: false });
    if (error) throw error;
  };
  await subir(`${base}-fachada.jpg`, b.foto, 'image/jpeg');
  await subir(`${base}-soporte.${b.soporte.ext}`, b.soporte.blob, b.soporte.mime);
  const { error } = await sb.from('solicitudes').insert({
    cuenta: String(b.cuenta).trim(), orden, motivo: b.motivo, detalle: b.detalle?.trim() || null,
    foto_path: `${base}-fachada.jpg`, soporte_path: `${base}-soporte.${b.soporte.ext}`, soporte_tipo: b.soporte.tipo,
  });
  if (error) throw error;
}

function escogerRazon() {
  const pintarLista = filtro => RAZONES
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
