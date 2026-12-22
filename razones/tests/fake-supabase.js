// Cliente Supabase falso para la prueba de pantallas (sin red).
const rol = localStorage.getItem('fake_rol') || 'none';
const ids = { tecnico: 't1', supervisor: 's1', admin: 'a1', backoffice: 'o1' };
const uid = ids[rol];
const ahora = Date.now();
const db = {
  usuarios: [
    { id: 'a1', cedula: '1110000001', nombre: 'Yojan Corsy', rol: 'admin', estado: 'activo', creado_en: new Date(ahora - 9e7).toISOString() },
    { id: 's1', cedula: '1110000004', nombre: 'William Reina', rol: 'supervisor', estado: 'activo', creado_en: new Date(ahora - 9e7).toISOString() },
    { id: 't1', cedula: '1110000002', nombre: 'Juan Andrés Salcedo', celular: '3001112255', rol: 'tecnico', estado: 'activo', supervisor_nombre: 'William Reina', creado_en: new Date(ahora - 9e7).toISOString() },
    { id: 't2', cedula: '1110000009', nombre: 'Pedro Ríos', rol: 'tecnico', estado: 'activo', supervisor_nombre: 'Darwin Suárez', creado_en: new Date(ahora - 9e7).toISOString() },
    { id: 'o1', cedula: '1110000008', nombre: 'Lina Back', rol: 'backoffice', estado: 'activo', creado_en: new Date(ahora - 9e7).toISOString() },
    { id: 'p1', cedula: '1110000006', nombre: 'Pedro Pendiente', celular: '300', rol: 'backoffice', estado: 'pendiente', creado_en: new Date(ahora - 6e5).toISOString() },
  ],
  solicitudes: [
    { id: 1, tecnico_id: 't1', cuenta: '57699323', orden: '9509421', motivo: 'PROBLEMAS RED EXTERNA / ODN / HFC', detalle: 'Caja NAP sin puertos', foto_path: 't1/a.jpg', soporte_path: 't1/b.jpg', soporte_tipo: 'imagen', estado: 'pendiente', creado_en: new Date(ahora - 24e4).toISOString() },
    { id: 2, tecnico_id: 't1', cuenta: '61408236', orden: '9468065', motivo: 'CLIENTE NO ATIENDE', estado: 'autorizada', respondido_por: 's1', respondido_en: new Date(ahora - 6e4).toISOString(), foto_path: 't1/c.jpg', soporte_path: 't1/d.m4a', soporte_tipo: 'audio', creado_en: new Date(ahora - 6e5).toISOString() },
    { id: 8, tecnico_id: 't2', cuenta: '77778888', orden: '9800001', motivo: 'PERMISOS DE ADMINISTRACION', foto_path: 't2/a.jpg', soporte_path: 't2/b.jpg', soporte_tipo: 'imagen', estado: 'pendiente', creado_en: new Date(ahora - 18e4).toISOString() },
    { id: 9, tecnico_id: 't2', cuenta: '12121212', orden: '9100001', motivo: 'MAL AGENDADO/MAL PROGRAMADO', estado: 'autorizada', respondido_por: 's1', respondido_en: new Date(ahora - 40 * 864e5).toISOString(), foto_path: 't2/x.jpg', soporte_path: 't2/y.jpg', soporte_tipo: 'imagen', creado_en: new Date(ahora - 40 * 864e5).toISOString() },
    { id: 7, tecnico_id: 't1', cuenta: '44445555', orden: '9400001', motivo: 'CLIENTE NO ATIENDE', estado: 'autorizada', respondido_por: 's1', respondido_en: new Date(ahora - 3e5).toISOString(), foto_path: 't1/vencido-f.jpg', soporte_path: 't1/vencido-s.jpg', soporte_tipo: 'imagen', creado_en: new Date(ahora - 4e5).toISOString() },
    { id: 5, tipo: 'gestion', tecnico_id: 't1', cuenta: '11112222', orden: '9600001', motivo: 'CLIENTE NO ATIENDE', detalle: 'No abre', foto_path: 't1/g.jpg', soporte_path: null, soporte_tipo: null, estado: 'pendiente', creado_en: new Date(ahora - 12e4).toISOString() },
  ],
};
db.sin_autorizacion = ['backoffice', 'admin', 'supervisor'].includes(rol) ? [
  { id: 1, fecha: '2026-12-17', orden: '9512345', tecnico: 'CARLOS PEREZ', motivo_ofs: 'CLIENTE NO ATIENDE', motivo_app: null, tipo: 'sin_autorizacion' },
  { id: 2, fecha: '2026-12-18', orden: '9512346', tecnico: 'ANA DIAZ', motivo_ofs: 'PERMISOS DE ADMINISTRACION', motivo_app: 'CLIENTE NO ATIENDE', tipo: 'razon_distinta', respondio: 'William Reina' },
  { id: 3, fecha: '2026-12-18', orden: '9512348', tecnico: 'EVA RUIZ', motivo_ofs: 'CLIENTE NO ATIENDE', motivo_app: 'CLIENTE NO ATIENDE', tipo: 'autorizada', respondio: 'Darwin Suárez', supervisor: 'Darwin Armando Suarez Silva' },
] : [];
// Imita las reglas de la base: las gestiones solo las ven el técnico dueño, back office y admin.
if (!['backoffice', 'admin', 'tecnico'].includes(rol)) db.solicitudes = db.solicitudes.filter(x => x.tipo !== 'gestion');
db.personas = db.usuarios.filter(u => u.estado === 'activo').map(({ id, nombre, rol, supervisor_nombre }) => ({ id, nombre, rol, supervisor_nombre }));
window.__llamadas = [];
function consulta(tabla) {
  let filas = [...(db[tabla] ?? [])]; let uno = false; let err = null;
  if (!db[tabla]) err = { message: 'relation does not exist' };
  const q = {
    select() { return q; }, order() { return q; }, limit() { return q; },
    range(a, b) { filas = filas.slice(a, b + 1); return q; },
    eq(c, v) { filas = filas.filter(f => f[c] === v); return q; },
    neq(c, v) { filas = filas.filter(f => f[c] !== v); return q; },
    gte(c, v) { filas = filas.filter(f => f[c] >= v); return q; },
    in(c, vs) { filas = filas.filter(f => vs.includes(f[c])); return q; },
    maybeSingle() { uno = true; return q; },
    insert(fila) { window.__llamadas.push(['insert', tabla, fila]); return Promise.resolve({ error: null }); },
    then(ok) { return Promise.resolve(err ? { data: null, error: err } : { data: uno ? filas[0] ?? null : filas, error: null }).then(ok); },
  };
  return q;
}
export function createClient() {
  return {
    auth: {
      getSession: async () => ({ data: { session: uid ? { user: { id: uid, email: '1110000002@razones.local' } } : null } }),
      signInWithPassword: async () => ({ error: { message: 'Invalid login credentials' } }),
      signUp: async () => ({ error: null }), signOut: async () => { localStorage.removeItem('fake_rol'); },
    },
    from: consulta,
    rpc: async (fn, args) => {
      window.__llamadas.push(['rpc', fn, args]);
      if (fn === 'supervisores') return { data: ['Alexander Pedraza', 'Darwin Suárez', 'Dilmer Castillo Peralta', 'Edwar Lozano', 'Jeisson Edelber Rivas Segovia', 'Juan Pablo Forero', 'Oscar Pedrozo', 'William Reina'].map(nombre => ({ nombre })), error: null };
      if (fn === 'soportes_todos') return { data: ['t1/a.jpg', 't1/b.jpg'], error: null };
      if (fn === 'reiniciar_app') return { data: { solicitudes: 2, cruces: 0, archivos: 2, cuentas: 3 }, error: null };
      if (fn === 'cambiar_supervisores') return { data: args.p_cambios.length, error: null };
      if (fn === 'tomar') return { data: { ok: true }, error: null };
      if (fn === 'responder') { db.solicitudes.find(s => s.id === args.p_id).estado = args.p_autorizar ? 'autorizada' : 'rechazada'; return { data: { ok: true }, error: null }; }
      return { data: null, error: null };
    },
    storage: { from: () => ({ remove: async (lista) => { window.__llamadas.push(['remove', lista]); return { error: null }; }, upload: async () => ({ error: null }), createSignedUrl: async (p) => /vencido/.test(p) ? { data: null, error: { message: 'Object not found' } } : ({ data: { signedUrl: 'logo-conectar.png' } }) }) },
  };
}
