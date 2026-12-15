# Autorización de razones No Done — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A phone web app where technicians request No Done razones with mandatory supports and only registered, approved encargados can authorize them, plus a daily OFS cross-check.

**Architecture:** Static page (vanilla HTML + ES modules) served from this repo's GitHub Pages under `/razones/`; Supabase (free plan) provides auth, Postgres with RLS, private storage. All trust rules (who authorized, claims, roles, admin actions) live in Postgres `security definer` functions and RLS, never in the browser. The 7:10 task calls one read-only RPC for the cross-check.

**Tech Stack:** HTML/CSS/JS (ES modules, no build), `@supabase/supabase-js@2` from jsdelivr, Postgres 16 (local, for SQL tests), `node:test`, Python 3 + pytest (cross-check).

**Spec:** `docs/superpowers/specs/2026-12-15-autorizacion-razones-design.md` (razones in `docs/superpowers/specs/razones_ofs.json`). Screens: https://claude.ai/artifact/LEEpMqdJz66daLzf4LeUuy

## Global Constraints

- Cost zero: Supabase free plan only (500 MB DB, 1 GB storage); no SMS/email providers.
- Login = cédula + password; internal email `<cédula>@razones.local`; email confirmation disabled.
- Roles exactly: `tecnico`, `supervisor`, `interventor`, `backoffice`, `admin` (admin = Yojan only).
- New accounts start `estado = 'pendiente'`; only admin moves to `activo`/`rechazado`/`inactivo`.
- A solicitud cannot exist without both `foto_fachada` and `soporte` (captura image or audio).
- `motivo` must be one of the 25 habilitadas in `razones_ofs.json`, stored with OFS text verbatim.
- `autorizado_por`, `respondido_en`, `revisando_por` are set only by DB functions from `auth.uid()`.
- Rejection requires a non-empty comment.
- Claim ("La revisa X") expires after 5 minutes.
- Images resized on the phone to ≤1024 px, JPEG, ≤150 KB each; audio ≤2 MB.
- Files deleted after 60 days (ruling, see below); the solicitud row stays forever.
- No cédulas or supports reachable without a session; storage bucket `soportes` is private.
- Never write to OFS. UI copy in Spanish, colors/logo from the approved design.

**Ruling (plan vs spec):** spec proposed 90-day retention and a new repo. 40 solicitudes/day × ~300 KB = ~12 MB/day, so 90 days (~1.1 GB) exceeds the 1 GB free storage; plan uses 60 days and 150 KB images. App lives in this repo at `/razones/` (already on GitHub Pages) instead of a new repo. Both reported to Yojan.

## Review Focus

1. Two encargados press "Autorizar" on the same solicitud within a second → exactly one wins; the other sees "Ya la respondió <nombre>". (Task 2 test `responder_concurrente`.)
2. A técnico calls the REST API directly to set `estado='autorizada'` or `autorizado_por` → denied. (Task 2 test `tecnico_no_puede_autorizar`.)
3. Same orden submitted twice by the técnico (resend) → second insert refused while one is pendiente/autorizada; allowed again after rechazada. (Task 2 test `orden_duplicada`.)
4. Cédula typed with dots/spaces ("1.005.912.707") → same account as "1005912707". (Task 1 test `normalizarCedula`.)
5. Phone photo of 6 MB / HEIC-sized → resized under 150 KB before upload; files over limits rejected with a clear message. (Task 4 test `planDeReduccion` + bucket limit in Task 2.)

---

### Task 1: App skeleton and pure logic

**Files:**
- Create: `razones/index.html`, `razones/app.css`, `razones/logo-conectar.png` (from design project)
- Create: `razones/js/logica.js`, `razones/js/razones.js`
- Test: `razones/tests/logica.test.mjs`

**Interfaces:**
- Produces (`logica.js`): `normalizarCedula(txt: string) -> string` (digits only, 5–12 long, else throws `Error('Cédula inválida')`); `correoInterno(cedula) -> string` = `${cedula}@razones.local`; `validarSolicitud({cuenta, orden, motivo, foto, soporte}) -> string[]` (list of Spanish error messages, empty when valid); `hace(fechaISO, ahora: Date) -> string` ("hace 4 min", "hace 2 h", "ayer"); `planDeReduccion(ancho, alto, max=1024) -> {ancho, alto}` keeps aspect ratio.
- Produces (`razones.js`): `RAZONES: {ofs: string, texto: string}[]` — 25 entries, `ofs` verbatim from `razones_ofs.json.habilitadas` (deduped "Actividad extensa" removed), `texto` = sentence-case label used in the design; sorted by `texto`.

- [ ] **Step 1: Write failing tests**

```js
test('normalizarCedula', () => {
  assert.equal(normalizarCedula(' 1.005.912.707 '), '1005912707');
  assert.throws(() => normalizarCedula('12a'), /Cédula inválida/);
});
test('validarSolicitud exige soportes y motivo OFS', () => {
  const ok = {cuenta:'61408236', orden:'9468065', motivo:'CLIENTE NO ATIENDE', foto:{}, soporte:{}};
  assert.deepEqual(validarSolicitud(ok), []);
  assert.ok(validarSolicitud({...ok, soporte:null}).some(m => /captura o grabación/.test(m)));
  assert.ok(validarSolicitud({...ok, motivo:'GESTIÓN TERCEROS'}).some(m => /razón/.test(m)));
  assert.ok(validarSolicitud({...ok, orden:'abc'}).some(m => /orden/i.test(m)));
});
test('RAZONES tiene 25 y conserva texto OFS', () => {
  assert.equal(RAZONES.length, 25);
  assert.ok(RAZONES.some(r => r.ofs === 'PROBLEMAS RED EXTERNA / ODN / HFC'));
  assert.ok(!RAZONES.some(r => /EXTENSA|ELITE|ALIADO/i.test(r.ofs)));
});
test('planDeReduccion', () => assert.deepEqual(planDeReduccion(4000, 3000), {ancho:1024, alto:768}));
test('hace', () => assert.equal(hace('2026-12-15T12:00:00-05:00', new Date('2026-12-15T12:04:00-05:00')), 'hace 4 min'));
```

- [ ] **Step 2:** Run `node --test razones/tests/` → FAIL (modules missing).
- [ ] **Step 3:** Implement `logica.js` and `razones.js` (cuenta and orden: digits only, orden may carry `_` suffix stripped). `index.html` = shell with header (logo badge as in design) and `<main id="app">`, loads `js/app.js` as module (stub that renders "Cargando…").
- [ ] **Step 4:** Run `node --test razones/tests/` → PASS.
- [ ] **Step 5:** Commit `feat(razones): esqueleto y lógica`.

### Task 2: Database schema, RLS and trusted functions

**Files:**
- Create: `razones/supabase/schema.sql`
- Test: `razones/supabase/tests/stub_supabase.sql` (creates `auth.users`, `auth.uid()` reading `current_setting('test.uid')`, `storage.objects`, roles `authenticated`/`anon`), `razones/supabase/tests/run.sh`, `razones/supabase/tests/casos.sql`

**Interfaces:**
- Tables: `usuarios(id uuid pk = auth.users.id, cedula text unique, nombre, celular, rol, supervisor_id uuid null, estado, creado_en, aprobado_por, aprobado_en)`; `razones(ofs text pk, texto, activa bool)`; `solicitudes(id bigserial, tecnico_id, cuenta, orden, motivo fk razones, detalle, foto_path, soporte_path, soporte_tipo ('imagen'|'audio'), estado ('pendiente'|'autorizada'|'rechazada'), revisando_por, revisando_desde, respondido_por, respondido_en, comentario, creado_en)`; unique partial index on `orden` where `estado <> 'rechazada'`.
- RPCs (all `security definer`, `search_path = public`):
  `registrar(p_cedula, p_nombre, p_celular, p_rol, p_supervisor uuid) -> void` (creates own usuarios row, rol ≠ admin, estado pendiente);
  `tomar(p_id bigint) -> json` (sets revisando if free or expired >5 min; returns `{ok, revisando_por_nombre}`);
  `responder(p_id bigint, p_autorizar bool, p_comentario text) -> json` (`update … where id=p_id and estado='pendiente'` — row-count 0 → `{ok:false, respondido_por_nombre}`; rejects empty comment when `p_autorizar=false`);
  `aprobar_registro(p_usuario uuid, p_estado text, p_rol text) -> void` (admin only);
  `cambiar_clave(p_usuario uuid, p_clave text) -> void` (admin only; `crypt(p_clave, gen_salt('bf'))` into `auth.users.encrypted_password`);
  `reporte_autorizaciones(p_token text, p_desde date, p_hasta date) -> table(orden, motivo, estado, respondido_por_nombre, respondido_en)` (token compared with `config.reporte_token`; no cédulas returned).
- RLS: técnico SELECT/INSERT own solicitudes (insert only with estado pendiente, no response fields); encargados (rol in supervisor/interventor/backoffice/admin and estado activo) SELECT all; no UPDATE/DELETE policies at all (changes only via RPC); usuarios: self SELECT, encargados SELECT nombre/rol of activos, admin SELECT all. Storage policies on `soportes`: insert into own folder `<uid>/…`, select own or if encargado activo; bucket limits 2 MB, MIME `image/jpeg`, `audio/*`.

- [ ] **Step 1: Write failing SQL tests** in `casos.sql`, each a `do $$ … $$` block that raises on failure, named in a comment: `registro_queda_pendiente`, `pendiente_no_ve_cola`, `tecnico_no_puede_autorizar` (direct UPDATE as técnico → 0 rows / error), `responder_guarda_quien` (respondido_por = the caller), `responder_concurrente` (second `responder` returns ok=false with first name), `rechazo_sin_comentario_falla`, `tomar_expira_5_min`, `orden_duplicada`, `solo_admin_aprueba`, `motivo_fuera_de_lista_falla`, `reporte_token_invalido_falla`.
- [ ] **Step 2:** `bash razones/supabase/tests/run.sh` (starts throwaway cluster with `pg_ctl` in /tmp, loads stub + schema + casos) → FAIL (schema missing).
- [ ] **Step 3:** Write `schema.sql` (idempotent: `create … if not exists`, `create or replace`), seeding `razones` from the 25 entries.
- [ ] **Step 4:** Run tests → all `OK <name>` lines, exit 0.
- [ ] **Step 5:** Commit `feat(razones): esquema, RLS y funciones`.

### Task 3: Login, registro and role routing

**Files:** Create `razones/js/app.js`, `razones/js/sesion.js`, `razones/js/config.js` (`SUPABASE_URL`, `SUPABASE_ANON_KEY` — public by design). Test: `razones/tests/rutas.test.mjs`.

**Interfaces:**
- Produces: `pantallaInicial(perfil: {rol, estado} | null) -> 'entrar'|'espera'|'tecnico'|'encargado'|'admin'` in `app.js` (exported, pure); `entrar(cedula, clave)`, `registrarse(datos)`, `salir()` in `sesion.js` using `correoInterno`.
- [ ] Step 1: test `pantallaInicial` (null→entrar; pendiente→espera; rechazado/inactivo→entrar with message flag; tecnico activo→tecnico; supervisor/interventor/backoffice→encargado; admin→admin).
- [ ] Step 2: run → FAIL. Step 3: implement; screens "Entrar" and "Crear cuenta" match artboard 1 (supervisor list from `usuarios` activos with rol supervisor, public via RPC `supervisores()` returning id+nombre only — add to schema.sql with a test `supervisores_sin_cedula`). Step 4: tests PASS (node + SQL). Step 5: commit.

### Task 4: Técnico — nueva solicitud, escoger razón, mis solicitudes

**Files:** Create `razones/js/tecnico.js`, `razones/js/imagen.js`. Test: `razones/tests/imagen.test.mjs`.

**Interfaces:**
- Consumes: `validarSolicitud`, `RAZONES`, `planDeReduccion`.
- Produces: `calidadesJPEG(bytesPorCalidad: (q)=>number, max=150000) -> number` (pure search over [0.8,0.7,0.6,0.5,0.4], returns first ≤ max, else throws `Error('La foto es muy pesada')`); `reducirImagen(file) -> Promise<Blob>` (canvas, uses the two pure functions).
- [ ] Step 1: tests for `calidadesJPEG` (picks 0.6 when sizes 300k/200k/140k; throws when all >150k) and `planDeReduccion` on portrait 3000×4000 → 768×1024.
- [ ] Step 2 FAIL → Step 3 implement: form per artboard 2 (send disabled until both supports; hint text "Falta la captura o grabación…"), razón picker per artboard 2b with search, upload to `soportes/<uid>/<orden>-fachada.jpg` and `-soporte.jpg|.m4a|.ogg`, then insert row; "Mis solicitudes" per artboard 3 showing quién autorizó/rechazó and comentario; refresh every 30 s. → Step 4 PASS → Step 5 commit.

### Task 5: Encargados — cola, búsqueda, autorizar, historial

**Files:** Create `razones/js/encargado.js`. Test: `razones/tests/cola.test.mjs`.

**Interfaces:**
- Produces: `ordenarCola(filas, ahora) -> filas` (oldest first; rows with active claim by someone else last, tagged `revisa: nombre`); `filtrar(filas, texto) -> filas` (matches orden, cuenta or técnico nombre, case/accent-insensitive).
- [ ] Step 1: tests `ordenarCola` (claim older than 5 min counts as free) and `filtrar` ("salcedo" matches "Juan Andrés Salcedo"; "9509" matches orden 9509421).
- [ ] Step 2 FAIL → Step 3 implement artboard 5 (search box, green notice when a row disappears because another person answered — diff between polls every 15 s, "La estás revisando" after `tomar`, signed URLs 10 min for supports, Rechazar requires comment, `responder` result ok=false shows "Ya la respondió <nombre>") and artboard 6 (historial with Hoy / Esta semana; "Sin autorizar en OFS" tab reads table `sin_autorizacion` filled by Task 7). → Step 4 PASS → Step 5 commit.

### Task 6: Admin — aprobar registros, roles, contraseñas

**Files:** Create `razones/js/admin.js`. Test: extend `casos.sql` (`admin_cambia_clave`, `no_admin_no_cambia_clave`).
- [ ] Step 1: SQL tests. Step 2: FAIL (if functions not yet complete). Step 3: artboard 4 — Pendientes (n) / Activos (n), Aprobar/Rechazar, change rol, desactivar, "Cambiar contraseña" (admin types new temporary password for the user; Claude never types real passwords). Admin also reaches the encargado screens via tabs. Step 4 PASS. Step 5 commit.

### Task 7: Puesta en marcha (Supabase + GitHub Pages) and end-to-end check

**Files:** Modify `razones/js/config.js`; create `razones/supabase/mantenimiento.sql` (table `sin_autorizacion(orden, fecha, motivo_ofs, tecnico, motivo_app, tipo)` encargados-readable; pg_cron daily 03:00 job that deletes `soportes` objects older than 60 days through `pg_net` → Storage API with the service key read from Supabase Vault; config row `reporte_token`).
- [ ] Step 1: Yojan creates the Supabase account/project himself (region São Paulo). Claude, in the browser with Yojan's session: disables email confirmation, runs `schema.sql` + `mantenimiento.sql` in the SQL editor, creates bucket `soportes` (private, 2 MB, MIME list), copies URL + anon key into `config.js`, stores service key in Vault (never in the repo or chat).
- [ ] Step 2: Yojan registers himself; Claude sets his row to `rol='admin', estado='activo'` in the SQL editor.
- [ ] Step 3: E2E script `razones/tests/e2e.mjs` (Playwright, against the live URL) with throwaway users técnico/supervisor/interventor: register → admin approves → técnico sends with two images → interventor sees it, supervisor sees "La revisa", interventor authorizes → técnico sees "Autorizada por …" → direct REST update as técnico denied. Expected: all steps `OK`. Then delete the throwaway users and files.
- [ ] Step 4: push; page at `https://yojanconectartv.github.io/dashboard-operacion/razones/` loads on a 390 px viewport with no console errors.
- [ ] Step 5: Commit `feat(razones): puesta en marcha`.

### Task 8: Cruce diario con OFS en la tarea de las 7:10

**Files:** Create `tools/cruce_razones.py`; Test `tests/test_cruce_razones.py`; modify the 7:10 scheduled task prompt.

**Interfaces:**
- Consumes: `reporte_autorizaciones` (Task 2), OFS No Done JSON already produced daily (`ofs_nodone_<día>.json`, entries `{ot, razon, ok}`).
- Produces: `cruzar(no_completados: list[dict], autorizaciones: list[dict]) -> dict` with keys `sin_autorizacion` (orden not authorized), `razon_distinta` (authorized motivo ≠ OFS razón), `rechazadas_razonadas` (app rejected but razonada in OFS); CLI `python3 -m tools.cruce_razones <json_ofs> <fecha>` prints a short Spanish summary and writes rows to `sin_autorizacion` via RPC `guardar_cruce(p_token, p_filas json)` (add to mantenimiento.sql with SQL test).
- [ ] Step 1: pytest cases: matching by orden number with `_` suffix stripped; razón compare case/accent-insensitive; empty OFS list → all empty.
- [ ] Step 2 FAIL → Step 3 implement → Step 4 `pytest -q` PASS (whole suite still 93+ green).
- [ ] Step 5: update 7:10 task prompt: after "RAZONES NO DONE", run the cruce for the previous business day and add a "Razonadas sin autorización" section (count + list) to Yojan's summary; token passed in the prompt. Commit `feat(razones): cruce diario`.

---

## Self-review notes

Spec coverage: registro aprobado (T2,T3,T6), roles (T2,T3), soportes obligatorios (T1,T2,T4), cola compartida + "la revisa" + primera respuesta vale (T2,T5), búsqueda (T5), comentario al rechazar (T2,T5), historial (T5), razones OFS (T1,T2,T4), cruce diario (T8), costo cero y retención (T7), logo/diseño (T1,T3–T6). Open spec question 1 (quién cierra en OFS) does not change the build: the cross-check compares the next morning either way.
