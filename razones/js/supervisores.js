// Cambio de supervisores desde un archivo (lógica pura, sin red).
const plano = s => String(s ?? '').toUpperCase().normalize('NFD').replace(/\p{M}/gu, '').replace(/[^A-Z0-9 ]/g, ' ').trim();
const palabras = s => plano(s).split(/\s+/).filter(Boolean);

// Un nombre del archivo corresponde a un supervisor de la lista si trae su primer nombre
// y además su apellido (o todas sus palabras si el nombre es de dos), o si es solo un primer nombre único.
// Si coinciden dos, no se adivina.
export function emparejarSupervisor(texto, lista) {
  const t = new Set(palabras(texto));
  if (!t.size) return null;
  const hits = lista.filter(nombre => {
    const p = palabras(nombre);
    if (!t.has(p[0])) return false;
    return p.length <= 2 ? p.every(x => t.has(x)) : p.slice(1).some(x => t.has(x));
  });
  if (hits.length === 1) return hits[0];
  // Solo el primer nombre (p. ej. "DILMER"): vale si ningún otro supervisor se llama igual.
  if (t.size === 1) {
    const solo = lista.filter(nombre => palabras(nombre)[0] === [...t][0]);
    if (solo.length === 1) return solo[0];
  }
  return null;
}

// tabla: arreglo de filas (la primera con encabezados). Busca CEDULA, SUPERVISOR y (si existe) NOMBRE.
export function filasDesdeTabla(tabla) {
  const i = tabla.findIndex(f => f.some(c => plano(c) === 'CEDULA') && f.some(c => plano(c) === 'SUPERVISOR'));
  if (i < 0) throw new Error('El archivo debe tener las columnas CEDULA y SUPERVISOR.');
  const enc = tabla[i].map(plano);
  const iC = enc.indexOf('CEDULA'), iS = enc.indexOf('SUPERVISOR'), iN = enc.indexOf('NOMBRE');
  return tabla.slice(i + 1)
    .map(f => ({ cedula: String(f[iC] ?? '').replace(/\D/g, ''), nombre: iN >= 0 ? String(f[iN] ?? '').trim() : '', supervisor: String(f[iS] ?? '').trim() }))
    .filter(f => f.cedula && f.supervisor);
}

export function planCambios(filas, tecnicos, lista) {
  const porCedula = new Map(tecnicos.map(t => [String(t.cedula), t]));
  const vistos = new Set(); const noReconocidos = new Set();
  const plan = { cambios: [], sinCambio: 0, noRegistrados: 0, noReconocidos: [] };
  for (const f of filas) {
    const sup = emparejarSupervisor(f.supervisor, lista);
    if (!sup) { noReconocidos.add(f.supervisor); continue; }
    if (vistos.has(f.cedula)) continue;
    vistos.add(f.cedula);
    const t = porCedula.get(f.cedula);
    if (!t) plan.noRegistrados++;
    else if (t.supervisor_nombre === sup) plan.sinCambio++;
    else plan.cambios.push({ cedula: f.cedula, nombre: t.nombre, de: t.supervisor_nombre ?? '—', a: sup });
  }
  plan.noReconocidos = [...noReconocidos];
  return plan;
}

// CSV simple (coma o punto y coma) → tabla.
export function tablaDesdeCSV(texto) {
  const lineas = String(texto).replace(/^﻿/, '').split(/\r?\n/).filter(l => l.trim());
  const sep = (lineas[0]?.split(';').length ?? 0) > (lineas[0]?.split(',').length ?? 0) ? ';' : ',';
  return lineas.map(l => l.split(sep).map(c => c.replace(/^"|"$/g, '').trim()));
}
