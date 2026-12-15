// Se pega en una pestaña de Chrome (cualquier página https) desde la tarea de las 7:10.
// El espacio de trabajo no llega a supabase.co; el navegador de Yojan sí.
// razonesReporte(url, anonKey, token, desde, hasta, archivo) -> descarga JSON a Descargas.
// razonesGuardarCruce(url, anonKey, token, fecha, filas) -> número de filas guardadas.
window.razonesReporte = async (url, key, token, desde, hasta, archivo) => {
  const r = await fetch(`${url}/rest/v1/rpc/reporte_autorizaciones`, {
    method: 'POST', headers: { apikey: key, Authorization: `Bearer ${key}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({ p_token: token, p_desde: desde, p_hasta: hasta }),
  });
  if (!r.ok) throw new Error(`reporte ${r.status}: ${await r.text()}`);
  const datos = await r.json();
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify(datos)], { type: 'application/json' }));
  a.download = archivo; document.body.appendChild(a); a.click(); a.remove();
  return datos.length;
};
window.razonesGuardarCruce = async (url, key, token, fecha, filas) => {
  const r = await fetch(`${url}/rest/v1/rpc/guardar_cruce`, {
    method: 'POST', headers: { apikey: key, Authorization: `Bearer ${key}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({ p_token: token, p_fecha: fecha, p_filas: filas }),
  });
  if (!r.ok) throw new Error(`guardar ${r.status}: ${await r.text()}`);
  return r.json();
};
