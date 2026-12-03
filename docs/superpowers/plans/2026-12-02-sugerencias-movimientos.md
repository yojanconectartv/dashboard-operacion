# Sugerencias de movimiento de técnicos — Plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Que el tablero público muestre a diario, por supervisor, su proyección de cierre, su bono proyectado y el mejor intercambio de técnicos entre carpetas (o "no hace falta mover a nadie").

**Architecture:** Tres scripts nuevos de Python en `tools/` generan JSON en `data/` dentro del proceso diario que ya existe (tarea programada "Actualizar dashboard efectividad", 5:58 p. m.). `fact_dias.py` saca el rendimiento por técnico, carpeta y día de los Excel "Seguimiento Operacion"; `asignacion.py` saca la asignación vigente técnico → supervisor → carpeta de la Hoja1 de `Control_Personal_y_Actividades reporte.xlsx`; `sugerencias.py` calcula proyección, bono e intercambios. `tools/page.html` agrega una sección que solo dibuja `data/sugerencias.json`.

**Tech Stack:** Python 3 + pandas + pytest; HTML + d3 (ya cargado) en `tools/page.html`; capa `tools/shim.js`.

**Spec:** `docs/superpowers/specs/2026-12-02-sugerencias-movimientos-design.md`

## Global Constraints

- El sitio es público: ningún JSON nuevo lleva cédula, teléfono ni placa. Solo nombres de técnicos y supervisores, como ya pasa hoy.
- Supervisores incluidos: Darwin Suárez, Jeisson Rivas, William Reina, Edwar Lozano, Alexander Pedraza y Juan Pablo Forero (mismo `SUPERV` que `prep.py` e `inicio_fin.py`). Se excluyen Pymes y Dilmer.
- Metas: las de conectarapp.lat (Bonificaciones nueva → mes → columna Meta), que reemplazan a las de `data/metas.json`.
- Movimiento = intercambio 1 a 1 entre dos técnicos del mismo supervisor en carpetas distintas. Nunca se cruzan supervisores ni se cambian los cupos.
- Calidad: ≤85 % resta 15 %; 85,1–91,9 % no afecta; ≥92 % suma 15 %. Efectividad: <75 % resta 15 %; 75–77,9 % no afecta; ≥78 % suma 15 %. Esto aplica con bono ppto. (cumplimiento ≥90 %). Sin ppto.: $250.000 por cada indicador en verde, más lo que diga la escala capturada en la Tarea 1.
- Proyección = acumulado ÷ días hábiles transcurridos × días hábiles del mes.
- Umbrales iniciales: historial mínimo de 5 días en los últimos 3 meses; ganancia mínima de un escalón o $100.000; tolerancia de estabilidad del 10 %; máximo 2 intercambios; sin proyección con menos de 3 días hábiles transcurridos.
- Todo texto visible en español.
- No se tocan `prep.py` (vive en el prompt de la tarea programada), el dashboard artifact de Claude ni `datasets/metas`.

## Review Focus

1. Nombres de técnico escritos distinto entre Hoja1 y los Excel de seguimiento (tildes, orden, `?`). Se cruzan con `toks`/`norm` y difflib con cutoff 0,85, como en `prep.py`. Los que no cruzan se listan en `avisos` y se tratan como técnicos sin historial. → test en Tarea 3.
2. Técnico nuevo sin historial en ninguna carpeta: se usa el promedio de la carpeta con efectividad relativa 1,0, y la sugerencia lo marca "(sin historial)". → test en Tarea 4.
3. Mes sin metas cargadas: la sección dice "Faltan las metas de <Mes>" y el resto del tablero sigue funcionando. → test en Tarea 4 (CLI) y Tarea 5.
4. Último día hábil (quedan 0 días): no hay intercambios y el mensaje es "Ya no quedan días hábiles en el mes". → test en Tarea 4.
5. Supervisor con todos sus técnicos en una sola carpeta (por ejemplo, tras el reparto de diciembre): no hay candidatos y aparece "No hace falta mover a nadie". No debe fallar. → test en Tarea 4.

---

### Task 1: Datos de referencia — escala del bono, metas y festivos

**Files:**
- Create: `data/escala_bono.json`
- Modify: `data/metas.json` (reemplazar las metas por las de conectarapp.lat para 2026-11 y 2026-12)
- Create: `tools/festivos_co.csv`
- Test: `tests/test_datos.py`

**Interfaces:**
- Produces:
  - `data/escala_bono.json`: `{"escalones": [{"desde": 0.90, "bono": 800000}, ...], "calidad": {"rojo_max": 0.85, "verde_min": 0.92}, "efectividad": {"rojo_max": 0.75, "verde_min": 0.78}, "ajuste": 0.15, "sin_ppto_verde": 250000, "sin_ppto_base": <valor capturado>}`. `desde` es una fracción; `escalones` va ordenado de menor a mayor.
  - `data/metas.json`: `[{"mes": "YYYY-MM", "supervisor": "<nombre SUPERV>", "meta": int, "dias_habiles": int}]`, con el mismo esquema de hoy.
  - `tools/festivos_co.csv`: una columna `fecha` (YYYY-MM-DD) con los festivos de Colombia de 2026 y 2027.

- [ ] **Step 1:** En el navegador integrado (sesión del usuario en conectarapp.lat), abrir Bonificaciones nueva → botón "Escala del bono" y copiar la tabla completa de escalones. Pasar el cursor por el bono de un supervisor de Ibagué que esté por debajo del 90 % en noviembre (Alexander Pedraza) y anotar la regla "sin ppto." completa del tooltip (la cabecera dice "$ 250.000 c/u en verde sin ppto.; $ 200…"). Con eso se llena `sin_ppto_base`. Si el usuario no está conectado, pedirle que inicie sesión; nunca escribir su contraseña.
- [ ] **Step 2:** En la misma página, mes Nov 2026 y Dic 2026, filtro de ciudad Ibagué: anotar la Meta de cada supervisor y los días hábiles. Los días hábiles son los "días laborables" del tooltip de "Proy."; si no aparecen, contar de lunes a sábado sin festivos. Escribir `data/metas.json` usando los nombres de `SUPERV`.
- [ ] **Step 3: Escribir `tests/test_datos.py`**

```python
def test_escala_ordenada_y_empieza_en_90():
    e = json.load(open('data/escala_bono.json'))['escalones']
    assert e[0]['desde'] == 0.90
    assert all(a['desde'] < b['desde'] and a['bono'] < b['bono'] for a, b in zip(e, e[1:]))

def test_escala_coincide_con_noviembre():
    # Valores observados en conectarapp.lat, noviembre 2026
    from tools.bono import bono_ppto   # se crea en la Tarea 2; este test queda en rojo hasta entonces
    esc = json.load(open('data/escala_bono.json'))
    assert bono_ppto(0.988, esc) == 1200000
    assert bono_ppto(0.964, esc) == 1100000
    assert bono_ppto(0.905, esc) == 800000
    assert bono_ppto(0.899, esc) == 0

def test_metas_noviembre_son_las_de_la_app():
    m = {(r['mes'], r['supervisor']): r['meta'] for r in json.load(open('data/metas.json'))}
    assert round(m[('2026-11', 'Jeisson Rivas')] / 1e6, 1) == 138.2
    assert round(m[('2026-11', 'Edwar Lozano')] / 1e6, 1) == 140.0
    assert {s for (mes, s) in m if mes == '2026-12'} >= {'Darwin Suárez', 'Jeisson Rivas', 'William Reina', 'Edwar Lozano', 'Alexander Pedraza', 'Juan Pablo Forero'}
```

- [ ] **Step 4:** Correr `python3 -m pytest tests/test_datos.py -k "not noviembre or metas" -v`. Esperado: PASS los dos tests de datos (el de la escala con `bono_ppto` se valida en la Tarea 2).
- [ ] **Step 5: Commit** `git add data/escala_bono.json data/metas.json tools/festivos_co.csv tests/test_datos.py && git commit -m "Datos: escala del bono, metas de conectarapp y festivos"`

---

### Task 2: Cálculo del bono — `tools/bono.py`

**Files:**
- Create: `tools/bono.py`, `tools/__init__.py` (vacío), `tests/__init__.py` (vacío)
- Test: `tests/test_bono.py`

**Interfaces:**
- Produces:
  - `bono_ppto(cumpl: float, escala: dict) -> int`: el bono del escalón más alto con `desde <= cumpl`; 0 si `cumpl < 0.90`.
  - `franja(valor: float, umbrales: dict) -> str`: `'rojo' | 'ambar' | 'verde'`. Rojo si `valor <= rojo_max` para calidad y si `valor < rojo_max` para efectividad (ver la llamada en `bono_total`); verde si `valor >= verde_min`.
  - `bono_total(cumpl: float, efect: float, calid: float, escala: dict) -> dict`: devuelve `{"ppto": int, "ajuste_calidad": int, "ajuste_efectividad": int, "total": int, "franja_calidad": str, "franja_efectividad": str}`. No incluye la sombrilla.
  - `siguiente_escalon(cumpl: float, escala: dict) -> dict | None`: `{"desde": float, "bono": int}` del primer escalón con `desde > cumpl`.

- [ ] **Step 1: Escribir los tests** (casos reales de noviembre, sin sombrilla, tomados de los tooltips de conectarapp)

```python
ESC = json.load(open('data/escala_bono.json'))
def test_jeisson_nov():   # 98,8 % · ef 79,6 % verde · cal 88,2 % ámbar
    assert bono_total(0.988, 0.796, 0.882, ESC)['total'] == 1380000
def test_vega_nov():      # 120,9 % · ef 72,7 % rojo · cal 82,9 % rojo
    assert bono_total(1.209, 0.727, 0.829, ESC)['total'] == 1190000
def test_limites_franjas():
    b = bono_total(1.0, 0.75, 0.85, ESC); assert (b['franja_efectividad'], b['franja_calidad']) == ('ambar', 'rojo')
    b = bono_total(1.0, 0.78, 0.92, ESC); assert (b['franja_efectividad'], b['franja_calidad']) == ('verde', 'verde')
def test_sin_ppto_usa_regla_capturada():   # Alexander nov: 87,3 % · ef 74,7 % · cal 90,0 %
    assert bono_total(0.873, 0.747, 0.900, ESC)['total'] == ESC['sin_ppto_base']
def test_siguiente_escalon():
    assert siguiente_escalon(0.894, ESC)['desde'] == 0.90
    assert siguiente_escalon(9.99, ESC) is None
```

- [ ] **Step 2:** `python3 -m pytest tests/test_bono.py tests/test_datos.py -v` → FAIL (no existe `tools.bono`).
- [ ] **Step 3:** Implementar `tools/bono.py` con las firmas de arriba. Los ajustes se calculan sobre `ppto` cuando `ppto > 0`; con `ppto == 0` el total es `sin_ppto_base + sin_ppto_verde × (número de indicadores en verde)`.
- [ ] **Step 4:** `python3 -m pytest tests/test_bono.py tests/test_datos.py -v` → PASS (todos).
- [ ] **Step 5: Commit** `git commit -am "Cálculo del bono según la escala de conectarapp"` (agregando los archivos nuevos).

---

### Task 3: Rendimiento por técnico/carpeta/día y asignación vigente

**Files:**
- Create: `tools/comun.py` (`SUPERV`, `toks`, `sup_of`, `norm`, `title`, `canon_carpeta`, `cruzar_nombre`), `tools/fact_dias.py`, `tools/asignacion.py`
- Test: `tests/test_fact_dias.py`, `tests/test_asignacion.py`, `tests/fixtures/` (Excel pequeños generados por los tests con pandas)

**Interfaces:**
- Produces:
  - `canon_carpeta(nombre: str) -> str | None`: lleva a los nombres de los cupos de Hoja1: `'Arreglos - PosVenta FTTH'`, `'Posventas'`, `'Instalaciones HFC'`, `'Arreglos HFC'`, `'Instalaciones FTTH'`, `'Desconexiones'`, `'Brownfield'`. Equivalencias: Presupuesto `Posventas HFC` → `Posventas`. En Actividades (`nice()` de `prep.py`): `Arreglos` → `Arreglos HFC`, `Instalaciones` → `Instalaciones HFC`, `Mantenimiento y posventas FTTH` → `Arreglos - PosVenta FTTH`, `Post venta` → `Posventas`. Lo demás (incluido `AUXILIAR CON MOTO OPERACIÓN` y lo que tenga "pymes") → `None`.
  - `cruzar_nombre(nombre: str, candidatos: list[str]) -> str | None`: cruce exacto por `norm` y, si no hay, difflib con cutoff 0,85.
  - CLI `python3 -I tools/fact_dias.py <salida.json> <excel1> [<excel2> ...]` → `data/rend_tecnico_carpeta.json`: `[{"mes", "carpeta", "supervisor", "tecnico", "dia": "YYYY-MM-DD", "valor": int, "actividades": int, "completadas": int}]`. Una fila por técnico, carpeta y día. `valor` sale de la pestaña Presupuesto (Precio × CANTIDAD_ACTIVIDAD) y `actividades`/`completadas` de la pestaña Actividades. Usa la misma corrección de fechas invertidas (`fix_dates`) y los mismos `drop_duplicates` que `prep.py`.
  - CLI `python3 -I tools/asignacion.py <salida.json> <Control_Personal.xlsx>` → `data/asignacion.json`: `{"asignacion": [{"supervisor", "carpeta", "tecnico"}], "cupos": [{"supervisor", "carpeta", "cupo": int}], "avisos": [str]}`. Lee la Hoja1, columnas NOMBRE/CARPETA/SUPERVISOR (L:P; no lee cédula, teléfono ni placa) y la tabla de cupos A1:H8 (los encabezados de las columnas B:H son los nombres de los supervisores y se cruzan con `sup_of`). Las filas de supervisores no reconocidos (por ejemplo Oscar Pedrozo) van a `avisos`.

- [ ] **Step 1: Tests**: `test_canon_carpeta_equivalencias` (cada equivalencia de arriba y `'AUXILIAR CON MOTO OPERACIÓN'` → None); `test_fact_dias_agrega_por_dia` (fixture con 2 técnicos, 2 días y 2 carpetas → las filas y valores esperados; una orden duplicada entre dos Excel cuenta una sola vez); `test_fact_dias_quita_pymes`; `test_asignacion_sin_datos_personales` (las llaves de cada fila son exactamente `{'supervisor','carpeta','tecnico'}`); `test_asignacion_cupos` (en un fixture con la tabla de cupos, Jeisson tiene `{'Brownfield': 3, 'Arreglos HFC': 2, ...}`); `test_supervisor_desconocido_va_a_avisos`; `test_cruce_nombre_con_tildes` (`'Angarita Saldaa Pedro Nel'` cruza con `'ANGARITA SALDAÑA PEDRO NEL'`).
- [ ] **Step 2:** `python3 -m pytest tests/test_fact_dias.py tests/test_asignacion.py -v` → FAIL.
- [ ] **Step 3:** Implementar `tools/comun.py`, `tools/fact_dias.py` y `tools/asignacion.py`. En `comun.py` va el `SUPERV`/`toks`/`sup_of` copiado de `inicio_fin.py`, que se deja intacto.
- [ ] **Step 4:** `python3 -m pytest tests -v` → PASS.
- [ ] **Step 5:** Prueba con datos reales: traer con `device_stage_files` los Excel "Seguimiento Operacion*.xlsx" y `Control_Personal_y_Actividades reporte.xlsx` de `C:\Users\usuario\OneDrive - CONECTAR TV SAS`. Correr los dos CLI y comprobar que la suma de `valor` de noviembre por supervisor en `rend_tecnico_carpeta.json` es igual al `facturado` de `data/resumen.json` para ese supervisor y mes.
- [ ] **Step 6: Commit** `git commit -m "Rendimiento diario por técnico y carpeta, y asignación vigente con cupos"`

---

### Task 4: Proyección e intercambios — `tools/sugerencias.py`

**Files:**
- Create: `tools/sugerencias.py`
- Test: `tests/test_sugerencias.py`

**Interfaces:**
- Consumes: `bono_total`, `bono_ppto`, `siguiente_escalon` (Tarea 2); `rend_tecnico_carpeta.json`, `asignacion.json` (Tarea 3); `metas.json`, `escala_bono.json`, `festivos_co.csv` (Tarea 1); `resumen.json` (calidad del mes por supervisor).
- Produces:
  - `dias_habiles(desde: date, hasta: date, festivos: set[date]) -> int`: cuenta de lunes a sábado, sin festivos, con ambos extremos incluidos.
  - `tasas(rend: DataFrame, hoy: date) -> DataFrame`: por (tecnico, carpeta) en los últimos 3 meses calendario hasta `hoy`: `dias`, `valor_dia`, `act_dia`, `efect`. Si `dias < 5`, `valor_dia` = promedio de la carpeta × (efectividad del técnico ÷ efectividad promedio de su carpeta actual). Si el técnico no tiene historial, la razón es 1,0 y `sin_historial = True`.
  - `situacion(sup: str, mes: str, hoy: date, ...) -> dict`: `{"prod_acum", "prod_proy", "meta", "cumpl_proy", "efect_proy", "calid", "bono": <bono_total>, "siguiente": <siguiente_escalon>, "falta_pesos", "dias_trans", "dias_rest"}`.
  - `evaluar(sup_situacion: dict, a: str, b: str, asign: dict, tasas) -> dict`: el técnico `a` pasa a la carpeta de `b` y viceversa durante `dias_rest`. Delta de producción = `dias_rest × (v(a,Y) + v(b,X) − v(a,X) − v(b,Y))`. Nueva efectividad = `(completadas_acum + dias_rest × Σ act_dia·efect) / (actividades_acum + dias_rest × Σ act_dia)`, sumando sobre todos los técnicos del supervisor con su carpeta después del intercambio. La calidad no cambia. Devuelve `{"a", "de_a", "b", "de_b", "delta_prod", "cumpl", "efect", "bono", "razon": str}`.
  - `sugerir(..., previas: dict | None) -> dict`: aplica las reglas del spec (válido solo si no baja de escalón ni de franja; ganancia ≥ un escalón o $100.000; un segundo intercambio solo si suma otro escalón; mantiene la sugerencia de ayer si sigue siendo válida y su ganancia está dentro del 10 % de la mejor).
  - CLI `python3 -I tools/sugerencias.py <data_dir> <hoy YYYY-MM-DD> [<sugerencias_previas.json>]` → escribe `<data_dir>/sugerencias.json`: `{"generado": "<ISO>", "mes": "YYYY-MM", "estado": "ok" | "sin_metas" | "pronto" | "fin_de_mes", "mensaje": str, "supervisores": [{"supervisor", "situacion", "intercambios": [...], "mensaje": str}], "avisos": [str]}`.

- [ ] **Step 1: Tests** (datos sintéticos armados en el test: 1 supervisor, 4 técnicos, 2 carpetas, meta y escala en memoria):
  - `test_dias_habiles_nov_2026` → `dias_habiles(date(2026,11,1), date(2026,11,30), festivos)` es igual a la cifra de `metas.json` para 2026-11.
  - `test_sugiere_intercambio_que_cruza_escalon`: proyección en 89,4 %; el intercambio del técnico rápido a la carpeta cara deja la proyección ≥ 90 % → 1 intercambio con `bono.ppto == 800000`.
  - `test_rechaza_si_efectividad_cae_a_rojo`: el único intercambio que sube la producción deja la efectividad en 74,9 % → sin intercambios.
  - `test_no_hace_falta_mover`: ningún intercambio sube de escalón ni gana $100.000 → `mensaje == "No hace falta mover a nadie"`.
  - `test_segundo_intercambio_solo_si_suma_escalon`.
  - `test_estabilidad_mantiene_previa`: la previa da 95 % de la ganancia de la mejor → se mantiene la previa.
  - `test_sin_historial_usa_promedio_carpeta`: aparece "(sin historial)" en `razon`.
  - `test_pronto_en_el_mes`: `hoy` = 2.º día hábil → `estado == "pronto"`, `mensaje` con "Proyección disponible desde el".
  - `test_fin_de_mes`: `dias_rest == 0` → `estado == "fin_de_mes"`, `mensaje == "Ya no quedan días hábiles en el mes"`.
  - `test_sin_metas`: mes sin metas → `estado == "sin_metas"`, `mensaje == "Faltan las metas de Diciembre"`.
  - `test_todos_en_una_carpeta`: 0 candidatos → "No hace falta mover a nadie".
  - `test_nunca_cruza_supervisores_ni_cambia_cupos`: con 2 supervisores, cada intercambio tiene a `a` y `b` del mismo supervisor y en carpetas distintas.
- [ ] **Step 2:** `python3 -m pytest tests/test_sugerencias.py -v` → FAIL.
- [ ] **Step 3:** Implementar `tools/sugerencias.py` con las firmas de arriba. La búsqueda es por fuerza bruta sobre los pares (≈11 técnicos por supervisor, ≈55 pares).
- [ ] **Step 4:** `python3 -m pytest tests -v` → PASS.
- [ ] **Step 5:** Con los JSON reales de la Tarea 3 y `hoy=2026-11-30`, comprobar que `cumpl` y `bono.total` de cada supervisor cuadran con conectarapp de noviembre (tolerancia de 1 punto de cumplimiento, porque la producción sale del Excel). Anotar las diferencias en el resumen de la tarea.
- [ ] **Step 6: Commit** `git commit -m "Proyección de cierre, bono e intercambios sugeridos"`

---

### Task 5: Sección "Sugerencias de movimiento" en el tablero

**Files:**
- Modify: `tools/shim.js` (agregar `'sugerencias'` a `IDS`)
- Modify: `tools/page.html` (nueva `<section class="ef-card" id="sugerencias">` justo después de `#indicadores`, con estilos `ef-*` y colores `--color-ok/warn/bad`)
- Test: `tests/test_web.py`

**Interfaces:**
- Consumes: `data/sugerencias.json` (Tarea 4) y `dash.params().sup`.

- [ ] **Step 1: Test** `test_web.py`: construye el sitio en una carpeta temporal con `build_web.py` y un `sugerencias.json` de ejemplo; abre `index.html` con Playwright (servido con `python3 -m http.server`) y comprueba:
  - existe `#sugerencias`;
  - con el filtro "Todos" aparece una tarjeta por supervisor;
  - con el supervisor "Jeisson Rivas" aparece solo la suya, con su proyección (por ejemplo "96,4 %"), el bono en pesos ("$ 1.100.000"), lo que le falta y el intercambio (nombres, carpeta origen → destino, ganancia, efectividad antes → después y la razón);
  - con `estado: "sin_metas"` se muestra el mensaje y el resto de secciones se dibuja igual;
  - no hay errores en la consola.
  Si Playwright no está: `pip install --break-system-packages playwright && python3 -m playwright install chromium`.
- [ ] **Step 2:** `python3 -m pytest tests/test_web.py -v` → FAIL.
- [ ] **Step 3:** Implementar la sección siguiendo el boceto del spec. Formato de pesos `$ 1.100.000`, porcentajes con una coma decimal (`96,4 %`). En la sección "Cumplimiento de metas", las metas ya vienen de `metas.json` y no necesitan cambios de código.
- [ ] **Step 4:** `python3 -m pytest tests -v` → PASS. Tomar una captura en escritorio y otra en móvil (375 px) y revisarlas.
- [ ] **Step 5: Commit** `git commit -m "Tablero: sección de sugerencias de movimiento"`

---

### Task 6: Conectar al proceso diario

**Files:**
- Modify: `README.md` (pasos mensuales: copiar metas desde conectarapp y actualizar la escala si cambia)
- Modify: el prompt de la tarea programada "Actualizar dashboard efectividad" (`trig_01R9uyyg6NTPiCA3KzqUsEYp`), con `update_trigger`

**Interfaces:**
- Consumes: los tres CLI de las Tareas 3 y 4.

- [ ] **Step 1:** Pedir al usuario confirmación explícita para cambiar su tarea programada y para hacer push al repo (`add_repo` con `access: "push"`).
- [ ] **Step 2:** Agregar al prompt, en el paso 6b, antes de `build_web.py`:
  1. traer también `Control_Personal_y_Actividades reporte.xlsx` de la misma carpeta;
  2. `cp data/sugerencias.json /tmp/sug_prev.json` si existe;
  3. `python3 -I tools/fact_dias.py "<salida>/rend_tecnico_carpeta.json" <excels seguimiento>`;
  4. `python3 -I tools/asignacion.py "<salida>/asignacion.json" "<Control_Personal>"`;
  5. copiar `data/metas.json` y `data/escala_bono.json` del repo a `<salida>`;
  6. `python3 -I tools/sugerencias.py "<salida>" <hoy> /tmp/sug_prev.json`.

  Si alguno de estos pasos falla, la página se publica igual sin sugerencias nuevas (se deja el `sugerencias.json` anterior) y el error se menciona en la respuesta final. Cambiar la regla "no borres ni cambies data/metas.json" por "data/metas.json y data/escala_bono.json solo los cambia el usuario". No tocar `prep.py` ni los pasos del dashboard artifact.
- [ ] **Step 3:** Ejecutar la tarea una vez (`fire_trigger`) y verificar en https://yojanconectartv.github.io/dashboard-operacion/ que la sección aparece con datos de diciembre.
- [ ] **Step 4: Commit** del README.
