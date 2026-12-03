# Dashboard de la operación

Efectividad, calidad, supervisiones y facturación de la operación de Conectar. Se actualiza cada día a las 6:00 p. m. desde el Excel de seguimiento.

## Sugerencias de movimiento

La sección "Sugerencias de movimiento" proyecta el cierre del mes de cada supervisor, calcula su bono (con la fórmula de conectarapp.lat, sin sombrilla) y sugiere intercambios de técnicos entre carpetas del mismo supervisor que lo suben de escalón sin bajar la efectividad.

Se genera en la actualización diaria con:

```
python3 -m tools.fact_dias <scratch>/rend_tecnico_carpeta.json <Seguimiento Operacion *.xlsx>
python3 -m tools.asignacion <scratch>/asignacion.json "<Control_Personal_y_Actividades reporte.xlsx>" <YYYY-MM>
cp data/metas.json data/escala_bono.json <salida prep>/resumen.json <scratch>/
python3 -m tools.sugerencias <scratch> <salida prep>/sugerencias.json <YYYY-MM-DD> data/sugerencias.json
```

`<scratch>` es una carpeta aparte: `rend_tecnico_carpeta.json` y `asignacion.json` llevan cédulas y **nunca** se publican.

### Cada mes (a mano)

1. En conectarapp.lat → IMM → Bonificaciones nueva, elegir el mes y copiar la Meta de cada supervisor a `data/metas.json` (`mes`, `supervisor`, `meta`, `dias_habiles` = lunes a sábado sin festivos).
2. Si cambia la escala del bono (botón "Escala del bono"), actualizar `data/escala_bono.json`.
3. La asignación de técnicos sale de la hoja del mes (por ejemplo "Diciembre") del Excel de control de personal.

Pruebas: `python3 -m pytest tests`.
