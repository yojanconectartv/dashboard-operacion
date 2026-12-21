// Razones No Done activas en OFS (A_NotDoneCode) habilitadas por Yojan el 2026-12-15.
// El 2026-12-21 pidió agregar "Cliente ya no desea el servicio" (también está en la tabla razones de Supabase).
// "ofs" es el texto exacto de OFS; "texto" es lo que ve el usuario.
export const RAZONES = [
 {
  "ofs": "CAMARA/SOLDADA O INUNDADA",
  "texto": "Cámara/soldada o inundada"
 },
 {
  "ofs": "CLIENTE NO ATIENDE",
  "texto": "Cliente no atiende"
 },
 {
  "ofs": "CLIENTE RECIBE PERO NO PUEDE ATENDER",
  "texto": "Cliente recibe pero no puede atender"
 },
 {
  "ofs": "CLIENTE YA NO DESEA EL SERVICIO",
  "texto": "Cliente ya no desea el servicio"
 },
 {
  "ofs": "DIRECCION Y/O DATOS ERRADOS",
  "texto": "Dirección y/o datos errados"
 },
 {
  "ofs": "DUCTOS INFRAESTRUCTURA PREDIO NO APTA",
  "texto": "Ductos infraestructura predio no apta"
 },
 {
  "ofs": "EQUIPOS CLIENTE NO APTOS/NO DISPONIBLES",
  "texto": "Equipos cliente no aptos/no disponibles"
 },
 {
  "ofs": "FACTORES CLIMÁTICOS / SEGURIDAD",
  "texto": "Factores climáticos / seguridad"
 },
 {
  "ofs": "FALTA DE MATERIALES",
  "texto": "Falta de materiales"
 },
 {
  "ofs": "FTTH CTO fisica diferente OT",
  "texto": "FTTH CTO física diferente a la OT"
 },
 {
  "ofs": "FTTH CTO no se encuentra",
  "texto": "FTTH CTO no se encuentra"
 },
 {
  "ofs": "FTTH Hilos Cruzados",
  "texto": "FTTH hilos cruzados"
 },
 {
  "ofs": "FTTH Potencia optica atenuda",
  "texto": "FTTH potencia óptica atenuada"
 },
 {
  "ofs": "FTTH Sin Potencia Óptica",
  "texto": "FTTH sin potencia óptica"
 },
 {
  "ofs": "FUERA ZONA/ SIN COBERTURA RED",
  "texto": "Fuera zona/ sin cobertura red"
 },
 {
  "ofs": "HFC Problema Niveles de Señal RF",
  "texto": "HFC problema niveles de señal RF"
 },
 {
  "ofs": "INSTALACION REQUIERE ANDAMIOS/ARNES",
  "texto": "Instalación requiere andamios/arnés"
 },
 {
  "ofs": "LLUVIA/ FACTORES CLIMATICOS",
  "texto": "Lluvia/ factores climáticos"
 },
 {
  "ofs": "MAL AGENDADO/MAL PROGRAMADO",
  "texto": "Mal agendado/mal programado"
 },
 {
  "ofs": "PERMISOS DE ADMINISTRACION",
  "texto": "Permisos de administración"
 },
 {
  "ofs": "PROBLEMAS RED EXTERNA / ODN / HFC",
  "texto": "Problemas red externa / ODN / HFC"
 },
 {
  "ofs": "PROBLEMAS SISTEMAS DE INFORMACIÓN",
  "texto": "Problemas sistemas de información"
 },
 {
  "ofs": "Puerto dañado/copado/no disponible",
  "texto": "Puerto dañado/copado/no disponible"
 },
 {
  "ofs": "REPLANTEAMIENTO VT",
  "texto": "Replanteamiento VT"
 },
 {
  "ofs": "UNIDAD POSIBLE FRAUDE",
  "texto": "Unidad posible fraude"
 },
 {
  "ofs": "VENTA DEVUELTA AL ASESOR",
  "texto": "Venta devuelta al asesor"
 }
];

// Solo se ofrecen las que la base acepta. Si no se pudo consultar la base, se ofrecen todas.
export function razonesDisponibles(filasBase) {
  if (!filasBase?.length) return RAZONES;
  const activas = new Set(filasBase.map(r => r.ofs));
  return RAZONES.filter(r => activas.has(r.ofs));
}
