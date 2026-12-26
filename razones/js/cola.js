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

// Agrupa las filas por supervisor del técnico (orden alfabético, "Sin supervisor" al final).
// Si quien mira es supervisor, su grupo va primero. Dentro de cada grupo se respeta el orden recibido.
export function agruparPorSupervisor(filas, primero = null) {
  const SIN = 'Sin supervisor';
  const mapa = new Map();
  for (const f of filas) {
    const k = f.supervisor || SIN;
    if (!mapa.has(k)) mapa.set(k, []);
    mapa.get(k).push(f);
  }
  const peso = k => (k === primero ? 0 : k === SIN ? 2 : 1);
  return [...mapa.entries()]
    .sort(([a], [b]) => peso(a) - peso(b) || a.localeCompare(b, 'es'))
    .map(([supervisor, filas]) => ({ supervisor, filas }));
}

// Supabase entrega máximo 1.000 filas por consulta: se piden tandas hasta traerlas todas.
// pagina(desde, hasta) debe devolver la consulta con un orden fijo y .range(desde, hasta).
export async function traerTodas(pagina, tanda = 1000) {
  const porId = new Map(); // si algo cambia entre tandas, una fila podría venir repetida
  for (let desde = 0; ; desde += tanda) {
    const { data, error } = await pagina(desde, desde + tanda - 1);
    if (error) throw error;
    data.forEach(f => porId.set(f.id, f));
    if (data.length < tanda) return [...porId.values()];
  }
}

// Buscar en Registros: por nombre (todas las palabras, sin tildes ni mayúsculas) o por cédula (con o sin puntos).
export function buscarUsuarios(usuarios, texto) {
  const q = plano(texto).trim();
  if (!q) return usuarios;
  const digitos = q.replace(/[\s.,]/g, '');
  if (/^\d+$/.test(digitos)) return usuarios.filter(u => String(u.cedula ?? '').includes(digitos));
  const palabras = q.split(/\s+/);
  return usuarios.filter(u => { const n = plano(u.nombre); return palabras.every(p => n.includes(p)); });
}
