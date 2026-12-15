// Decide la primera pantalla según la sesión y la ficha del usuario.
export function pantallaInicial(haySesion, perfil) {
  if (!haySesion) return 'entrar';
  if (!perfil) return 'registro';
  if (perfil.estado === 'pendiente') return 'espera';
  if (perfil.estado !== 'activo') return 'bloqueado';
  if (perfil.rol === 'tecnico') return 'tecnico';
  if (perfil.rol === 'admin') return 'admin';
  return 'encargado';
}
