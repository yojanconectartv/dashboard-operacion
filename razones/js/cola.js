// Lógica pura de la cola compartida de encargados.
export const MIN_RECLAMO = 5;
const plano = s => String(s ?? '').toLowerCase().normalize('NFD').replace(/\p{M}/gu, '');

export function ordenarCola(filas, ahora = new Date(), yo = null) {
  return filas.map(f => {
    const vigente = f.revisando_por && f.revisando_por !== yo &&
      (ahora - new Date(f.revisando_desde)) < MIN_RECLAMO * 60000;
    const copia = { ...f };
    delete copia.revisa;
    if (vigente) copia.revisa = f.revisando_nombre;
    return copia;
  }).sort((a, b) => (!!a.revisa - !!b.revisa) || (new Date(a.creado_en) - new Date(b.creado_en)));
}

export function filtrar(filas, texto) {
  const q = plano(texto).trim();
  if (!q) return filas;
  return filas.filter(f => [f.orden, f.cuenta, f.tecnico].some(v => plano(v).includes(q)));
}

// Ids que estaban en la lista anterior y ya no están en la nueva.
export function respondidasDesde(idsAntes, filasAhora) {
  const ahora = new Set(filasAhora.map(f => f.id));
  return idsAntes.filter(id => !ahora.has(id));
}
