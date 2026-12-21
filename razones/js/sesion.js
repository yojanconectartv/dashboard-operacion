import { createClient } from 'https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2/+esm';
import { SUPABASE_URL, SUPABASE_ANON_KEY } from './config.js?v=20261221g';
import { normalizarCedula, correoInterno } from './logica.js?v=20261221g';

export const sb = createClient(SUPABASE_URL, SUPABASE_ANON_KEY, {
  auth: { persistSession: true, autoRefreshToken: true },
});

export async function entrar(cedula, clave) {
  const { error } = await sb.auth.signInWithPassword({ email: correoInterno(normalizarCedula(cedula)), password: clave });
  if (error) throw error;
}

export async function registrarse({ cedula, nombre, celular, rol, supervisor, clave }) {
  const ced = normalizarCedula(cedula);
  if (!nombre || nombre.trim().length < 3) throw new Error('Escribe tu nombre completo.');
  if (!/^\d{7,10}$/.test(String(celular).replace(/\D/g, ''))) throw new Error('Escribe un celular válido.');
  if (rol === 'tecnico' && !supervisor) throw new Error('Escoge tu supervisor a cargo.');
  const { data: s } = await sb.auth.getSession();
  if (!s.session) {
    const { error } = await sb.auth.signUp({ email: correoInterno(ced), password: clave });
    if (error) throw error;
  }
  const { error } = await sb.rpc('registrar', {
    p_cedula: ced, p_nombre: nombre.trim(), p_celular: String(celular).replace(/\D/g, ''),
    p_rol: rol, p_supervisor_nombre: rol === 'tecnico' ? supervisor : null,
  });
  if (error) throw error;
}

export async function salir() { await sb.auth.signOut(); }

export async function perfil() {
  const { data: s } = await sb.auth.getSession();
  if (!s.session) return { haySesion: false, perfil: null };
  const { data, error } = await sb.from('usuarios').select('id,cedula,nombre,rol,estado').eq('id', s.session.user.id).maybeSingle();
  if (error) throw error;
  return { haySesion: true, perfil: data };
}

export async function supervisores() {
  const { data, error } = await sb.rpc('supervisores');
  if (error) throw error;
  return data;
}
