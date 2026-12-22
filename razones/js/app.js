import { pantallaInicial } from './rutas.js?v=20261222b';
import { cabecera, pintar, esc, mensajeError } from './ui.js?v=20261222b';
import { esNavidad } from './logica.js?v=20261222b';

let S; // módulo de sesión (se carga aparte para mostrar error si no hay internet)

export async function iniciar() {
  try {
    S = await import('./sesion.js?v=20261222b');
    const { haySesion, perfil } = await S.perfil();
    const p = pantallaInicial(haySesion, perfil);
    if (p === 'entrar') return pantallaEntrar();
    if (p === 'registro') return pantallaRegistro();
    if (p === 'espera') return pantallaEspera(perfil);
    if (p === 'bloqueado') return pantallaBloqueado(perfil);
    if (p === 'tecnico') return (await import('./tecnico.js?v=20261222b')).iniciar(perfil);
    if (p === 'encargado') return (await import('./encargado.js?v=20261222b')).iniciar(perfil);
    if (p === 'admin') return (await import('./admin.js?v=20261222b')).iniciar(perfil);
  } catch (e) {
    pintar(`${cabecera({ titulo: 'Razones No Done' })}<div class="cuerpo"><div class="aviso rojo">${esc(mensajeError(e))}</div>
      <button class="btn pri" onclick="location.reload()">Intentar de nuevo</button></div>`);
  }
}

function pantallaEntrar(msg = '') {
  const app = pintar(`${cabecera({ sub: 'Operación Ibagué', titulo: 'Razones No Done' })}
    <form class="cuerpo" id="f">
      ${msg ? `<div class="aviso rojo">${esc(msg)}</div>` : ''}
      <label>Cédula<input name="cedula" inputmode="numeric" autocomplete="username" required></label>
      <label>Contraseña<input name="clave" type="password" autocomplete="current-password" required></label>
      <button class="btn pri">Entrar</button>
      <p class="err" id="e"></p>
      <button type="button" class="btn plano" id="crear">¿No tienes cuenta? Crear cuenta</button>
    </form>`);
  app.querySelector('#crear').onclick = () => pantallaRegistro();
  app.querySelector('#f').onsubmit = async ev => {
    ev.preventDefault();
    const f = new FormData(ev.target); const b = ev.target.querySelector('.btn.pri');
    b.disabled = true; b.textContent = 'Entrando…';
    try { await S.entrar(f.get('cedula'), f.get('clave')); iniciar(); }
    catch (e) { app.querySelector('#e').textContent = mensajeError(e); b.disabled = false; b.textContent = 'Entrar'; }
  };
}

async function pantallaRegistro() {
  const { data: s } = await S.sb.auth.getSession();
  const conSesion = !!s.session;
  let sups = [];
  try { sups = await S.supervisores(); } catch { /* se valida al enviar */ }
  const app = pintar(`${cabecera({ sub: 'Operación Ibagué', titulo: 'Crear cuenta' })}
    <form class="cuerpo" id="f">
      <div class="aviso amar">Autorización de razones No Done. Tu cuenta queda pendiente hasta que la apruebe el administrador.</div>
      <label>Nombre completo<input name="nombre" autocomplete="name" required></label>
      <div class="fila2">
        <label>Cédula<input name="cedula" inputmode="numeric" required ${conSesion ? `value="${esc(s.session.user.email.split('@')[0])}" readonly` : ''}></label>
        <label>Celular<input name="celular" inputmode="tel" required></label>
      </div>
      <label>Rol<select name="rol" required>
        <option value="tecnico">Técnico</option><option value="supervisor">Supervisor</option>
        <option value="interventor">Interventor</option><option value="backoffice">Back office</option></select></label>
      <label id="lsup">Supervisor a cargo<select name="supervisor"><option value="">Escoge…</option>
        ${sups.map(x => `<option value="${esc(x.nombre)}">${esc(x.nombre)}</option>`).join('')}</select></label>
      ${conSesion ? '' : `<label>Contraseña <span class="nota">(mínimo 6)</span><input name="clave" type="password" minlength="6" autocomplete="new-password" required></label>`}
      <button class="btn pri">Enviar registro</button>
      <p class="err" id="e"></p>
      <button type="button" class="btn plano" id="volver">Ya tengo cuenta</button>
    </form>`);
  const rol = app.querySelector('[name=rol]');
  rol.onchange = () => { app.querySelector('#lsup').style.display = rol.value === 'tecnico' ? '' : 'none'; };
  app.querySelector('#volver').onclick = async () => { await S.salir(); pantallaEntrar(); };
  app.querySelector('#f').onsubmit = async ev => {
    ev.preventDefault();
    const f = Object.fromEntries(new FormData(ev.target)); const b = ev.target.querySelector('.btn.pri');
    b.disabled = true; b.textContent = 'Enviando…';
    try { await S.registrarse(f); iniciar(); }
    catch (e) { app.querySelector('#e').textContent = mensajeError(e); b.disabled = false; b.textContent = 'Enviar registro'; }
  };
}

function pantallaEspera(perfil) {
  const app = pintar(`${cabecera({ sub: perfil.nombre, titulo: 'Registro enviado' })}
    <div class="cuerpo"><div class="aviso amar">Tu cuenta queda pendiente hasta que la apruebe el administrador. Después podrás entrar.</div>
    <button class="btn pri" id="r">Revisar de nuevo</button><button class="btn plano" id="s">Salir</button></div>`);
  app.querySelector('#r').onclick = () => iniciar();
  app.querySelector('#s').onclick = async () => { await S.salir(); iniciar(); };
}

function pantallaBloqueado(perfil) {
  const app = pintar(`${cabecera({ sub: perfil.nombre, titulo: 'Cuenta sin acceso' })}
    <div class="cuerpo"><div class="aviso rojo">Tu cuenta fue ${perfil.estado === 'rechazado' ? 'rechazada' : 'desactivada'}. Habla con el administrador.</div>
    <button class="btn plano" id="s">Salir</button></div>`);
  app.querySelector('#s').onclick = async () => { await S.salir(); iniciar(); };
}

export async function salirYVolver() { await S.salir(); iniciar(); }

if (typeof document !== 'undefined') {
  document.body.classList.toggle('navidad', esNavidad());
  iniciar();
}
