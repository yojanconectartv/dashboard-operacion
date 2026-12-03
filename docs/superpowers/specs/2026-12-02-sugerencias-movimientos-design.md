# Sugerencias de movimiento de técnicos — diseño

Fecha: 2026-12-02 · Pedido por: Yojan Corsy (líder de operaciones, Ibagué)

## Para qué

Los supervisores de Ibagué cobran un bono mensual según tres cosas: cumplimiento del presupuesto (producción en pesos frente a su meta), efectividad y calidad. Hoy varios quedan justo por debajo de un escalón. En noviembre, Alexander, Darwin y William cerraron entre 87 % y 89 % con el corte en 90 % y se llevaron $230.000 en lugar de $800.000 o más. Se dan cuenta tarde.

Cada supervisor puede cambiar a sus técnicos de carpeta cuando quiera, y cada carpeta paga distinto. El tablero tiene que decirle a tiempo **si le conviene hacer un intercambio de técnicos entre carpetas, cuál, y qué ganaría**, para que todos cumplan y el ingreso del grupo sea parejo.

## Objetivos

- Cada día, después de la actualización de las 6 p. m., el tablero muestra por supervisor:
  - su proyección de cierre (producción, % de cumplimiento, efectividad y calidad) y en qué escalón del bono quedaría;
  - cuánto le falta para el siguiente escalón;
  - la mejor sugerencia de intercambio (o dos como máximo), con la ganancia estimada en producción y en escalón;
  - o, si ningún intercambio cambia el resultado, el mensaje "No hace falta mover a nadie".
- La sugerencia tiene que poder explicarse: qué técnico sale, cuál entra, en qué carpetas y con base en qué rendimiento.

## Lo que no entra

- Mover técnicos entre supervisores (el usuario lo descartó).
- Hacer los cambios en Oracle Field Service o en el Excel. El supervisor decide y lo hace él.
- Respuestas de correo (PQR, citaciones, planes de acción) y WhatsApp. Son proyectos aparte que van después.
- Reemplazar la liquidación oficial de conectarapp.lat. Esto es una guía, no la nómina.

## Lo que sería un fracaso aunque funcione

- Sugerir un intercambio que baja al supervisor de escalón o le tumba la efectividad o la calidad a la franja roja.
- Sugerir intercambios distintos cada día por variaciones pequeñas, lo que obliga a mover gente sin necesidad.
- Romper los cupos por carpeta.

## Restricciones

- **Cupos**: cada supervisor tiene un número fijo de técnicos por carpeta (Hoja1 del Excel). Un movimiento siempre es un intercambio uno a uno dentro del mismo supervisor.
- No hay otras restricciones: cualquier técnico puede ir a cualquier carpeta, en cualquier fecha.
- **Diciembre**: un supervisor está incapacitado y su personal se repartió entre los demás. Se usa la asignación vigente del Excel (hoja Diciembre / Hoja1), no la de noviembre.
- **El sitio es público** (GitHub Pages, sin login). Hoy no publica cédulas. Ver la pregunta abierta 2.
- conectarapp.lat es de la empresa y solo se consulta. No se integra.

## Reglas del bono (tomadas de conectarapp.lat, Bonificaciones nueva, nov 2026)

- **Bono por presupuesto**: $0 por debajo del 90 % de cumplimiento. Desde ahí sube por escalones (observados: 90,5 % → $800.000 · 96,4 % → $1,1M · 98,8 % → $1,2M · 101,9 % → $1,3M · 109 % → $1,4M · 114 % → $1,5M · 118 % → $1,6M · 121 % → $1,7M · 127 % → $1,8M · 134 % → $1,9M · 137 % → $2M · 148 % → $2,2M · 156 % → $2,3M). La tabla exacta está en el botón "Escala del bono" y se copia a `data/escala_bono.json`.
- **Calidad**, si hay bono ppto.: ≤85 % resta 15 %; de 85,1 % a 91,9 % no afecta; ≥92 % suma 15 %.
- **Efectividad**, si hay bono ppto.: <75 % resta 15 %; de 75 % a 77,9 % no afecta; ≥78 % suma 15 %.
- **Sin bono ppto.**: $250.000 por cada indicador en verde.
- **Sombrilla**: +1 % al bono de todos por cada punto de cumplimiento grupal por encima del 100 %. No se optimiza (es grupal), pero se muestra.
- **Proyección** (igual que conectarapp): lo acumulado ÷ días hábiles transcurridos × días hábiles del mes.

## Enfoques considerados

- **A. Cálculo dentro del flujo actual del tablero (elegido).** El tablero ya se regenera a diario desde el Excel. Se agregan las metas y la escala del mes, y el mismo proceso calcula las sugerencias. Es confiable y no depende de la sesión en conectarapp. Lo malo es que la producción sale del Excel y puede diferir un poco de la cifra oficial.
- **B. Proceso diario que lee conectarapp.lat con el navegador.** Usa cifras oficiales, pero necesita el computador encendido con la sesión abierta y se cae si la página cambia. Descartado por frágil.
- **C. Informe aparte (correo o página por supervisor).** Es un lugar más que revisar, y el usuario quiere las sugerencias en el tablero. Descartado.

El usuario eligió **A**.

## Cómo funciona hoy el tablero (repo `yojanconectartv/dashboard-operacion`)

- Un proceso diario a las 6 p. m. lee el Excel `Control_Personal_y_Actividades reporte.xlsx` de OneDrive, genera los JSON de `data/` y arma `index.html` con `tools/build_web.py` (a partir de `tools/page.html` y `tools/shim.js`).
- Datos que sirven para esto:
  - `fact_carpeta_tecnicos.json`: producción en pesos y órdenes por mes, carpeta, supervisor y técnico.
  - `carpeta_tecnicos.json`: total, completadas y efectividad por mes, carpeta, supervisor y técnico.
  - `metas.json`: meta y días hábiles por supervisor y mes.
  - `diario.json` y `resumen.json`: datos diarios y totales.
  - `tools/grupo_carpetas.csv`: carpeta fija de cada técnico del grupo.

## Diseño

### Datos nuevos

1. `data/escala_bono.json`: los escalones de cumplimiento → bono ppto., más los umbrales de calidad y efectividad y el valor sin ppto. Se carga a mano cuando cambie la escala.
2. `data/metas.json`: se reemplazan las metas por las de conectarapp.lat (noviembre y diciembre), y en adelante se carga cada mes.
3. **Cupos y asignación vigente**: técnico → supervisor → carpeta para el mes en curso, a partir de Hoja1 / hoja del mes del Excel.
4. `data/sugerencias.json`: lo genera el proceso diario.

### Cálculo (en el proceso diario, en Python, junto a los demás JSON)

Para cada supervisor:

1. **Situación actual**: producción acumulada, efectividad y calidad del mes; proyección al cierre; escalón proyectado y bono proyectado según la escala y los modificadores.
2. **Rendimiento esperado por técnico y carpeta**, en pesos por día hábil:
   - si el técnico tiene historial suficiente en esa carpeta (mínimo 5 días trabajados en los últimos 3 meses), se usa su promedio;
   - si no, se usa el promedio de la carpeta ajustado por la efectividad relativa del técnico (su efectividad ÷ la efectividad promedio de su carpeta actual).
   - Igual para la efectividad esperada.
3. **Candidatos**: todos los pares (técnico A en carpeta X, técnico B en carpeta Y, con X ≠ Y) del mismo supervisor. El intercambio aplica a los días hábiles que quedan del mes.
4. **Evaluación**: nueva proyección de producción, efectividad y calidad, y nuevo bono proyectado. Un intercambio es válido solo si no baja a ningún indicador de franja ni de escalón.
5. **Elección**: el intercambio que más sube el bono proyectado. Se prueba un segundo intercambio encima del primero y solo se muestra si suma otro escalón.
6. **Estabilidad**: solo se sugiere si la ganancia es al menos un escalón o $100.000 de bono proyectado. Si la sugerencia de ayer sigue siendo válida y casi igual de buena (dentro del 10 %), se mantiene la misma en vez de cambiarla.
7. **Inicio de mes**: con menos de 3 días hábiles transcurridos, la proyección no es confiable y se muestra "Proyección disponible desde el día X".

### Pantalla

Nueva sección **"Sugerencias de movimiento"** en el tablero, que responde al filtro de supervisor que ya existe:

```
JEISSON RIVAS                          Proyección: 96,4 %  →  escalón $1.100.000
Le faltan $3,3M para 98,8 % (escalón $1.200.000)

  Sugerencia: intercambiar
    Pedro X  (Arreglos HFC → Instalaciones FTTH)
    Juan Y   (Instalaciones FTTH → Arreglos HFC)
  Ganancia estimada: +$4,1M  →  99,9 %  →  escalón $1.200.000
  Efectividad 79,6 % → 79,1 % (sigue en verde) · Calidad sin cambio
  Por qué: Pedro produce $410 mil/día en instalaciones FTTH (oct); Juan $260 mil/día.
```

Si no conviene mover a nadie: "Vas en 121 %, escalón $1.700.000. Ningún intercambio te sube de escalón: no hace falta mover a nadie."

## Decisiones del builder (propuestas por Claude, el usuario puede corregir)

- El cálculo va en Python dentro del proceso diario y no en el navegador, para que el sitio siga siendo liviano y la lógica se pueda probar.
- Los umbrales (5 días de historial, 3 meses, ganancia mínima de $100.000 o un escalón, tolerancia del 10 %) son valores iniciales que se pueden ajustar.
- Las carpetas se cruzan con el mapeo de nombres que ya usa `inicio_fin.py`.

## Decisiones del usuario sobre lo que quedaba abierto

1. **Metas**: se usan las de conectarapp.lat, que son con las que se paga. Las de `metas.json` llevaban un 20 % adicional que el usuario había puesto como meta interna; se reemplazan por las de la app en todo el tablero. Cada mes se copian las metas de conectarapp.lat (Bonificaciones nueva → mes → columna Meta) a `metas.json`.
2. **Bono en pesos**: el tablero muestra el bono proyectado de cada supervisor en pesos, aunque el sitio sea público.
