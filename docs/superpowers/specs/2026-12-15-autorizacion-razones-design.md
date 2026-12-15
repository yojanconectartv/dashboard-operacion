# Autorización de razones No Done — diseño

Fecha: 2026-12-15 · Dueño: Yojan Corsy (Grupo Conectar, Ibagué)
Diseño de pantallas aprobado: https://claude.ai/artifact/LEEpMqdJz66daLzf4LeUuy

## Para qué

Hoy el técnico razona una visita en OFS y manda por WhatsApp una plantilla
(cuenta, orden, motivo, "quién autoriza", foto de fachada, captura o grabación).
El campo "quién autoriza" lo escribe el mismo técnico y muchas veces es falso,
así que nadie sabe por qué se razonó ni quién lo aprobó.

La app hace que la autorización la dé, de verdad, un encargado registrado, y
deja guardado quién fue y a qué hora. Es de uso interno.

## Objetivos

- Ninguna razón queda autorizada sin que un encargado real toque "Autorizar".
- Sin foto de fachada y captura/grabación no se puede enviar la solicitud.
- El motivo solo se escoge de las razones No Done de OFS habilitadas.
- Cualquier encargado puede ver quién autorizó cada razón.
- Cada mañana Yojan recibe las órdenes No completado de OFS que no tienen
  autorización en la app.

## No objetivos

- No cambia nada en OFS (la app no escribe en OFS; solo se lee OFS).
- No hay código único de autorización (decisión de Yojan).
- No reemplaza la gestión por back office cuando faltan soportes.

## Anti-objetivos (sería un fracaso aunque funcione)

- Que el técnico pueda escoger o escribir quién lo autoriza.
- Que cédulas, fotos o capturas queden visibles en internet sin iniciar sesión.
- Que cueste plata (Yojan no quiere pagar a nadie más).
- Que la solicitud se quede esperando a una sola persona.

## Usuarios y roles

| Rol | Qué hace |
|---|---|
| Técnico | Se registra, sube solicitudes, ve el estado de las suyas |
| Supervisor, interventor, back office | Ven todas las pendientes, buscan, autorizan o rechazan, ven el historial |
| Yojan (administrador) | Todo lo anterior + aprueba o rechaza registros, cambia roles, desactiva cuentas |

## Cómo funciona (lo decidido con Yojan)

1. **Registro.** Nombre, cédula, celular, rol, supervisor a cargo (técnicos) y
   contraseña. La cuenta queda "pendiente" hasta que Yojan la aprueba. Sin
   aprobar no puede entrar.
2. **Solicitud del técnico.** Cuenta, orden, motivo (lista de OFS), detalle,
   foto de fachada y captura de WhatsApp o grabación de la llamada. El botón
   de enviar está bloqueado hasta tener los dos soportes.
3. **Cola compartida (opción 1).** La solicitud les aparece a todos los
   encargados. Al abrirla queda marcada "La revisa <nombre>" para los demás.
   La primera respuesta vale; al responder sale de la lista de todos y aparece
   el aviso "<nombre> autorizó la orden X".
4. **Buscar.** El encargado puede buscar por orden, cuenta o técnico y abrir
   esa solicitud directamente.
5. **Responder.** Autorizar, o rechazar con comentario obligatorio.
6. **Historial "¿Quién autorizó?".** Búsqueda por orden, cuenta o técnico;
   filtros Hoy / Esta semana / Sin autorizar en OFS.
7. **Cruce diario.** La tarea de las 7:10 ya saca las razones No Done de OFS.
   Se le agrega: comparar las órdenes No completado del día anterior con las
   solicitudes autorizadas (por número de orden) y mandar a Yojan la lista de
   "razonadas sin autorización", y también las que se razonaron en OFS con
   una razón distinta a la autorizada.

## Razones permitidas

Las razones activas en OFS (enumeración `A_NotDoneCode`, 32 entradas), menos las 7 que
Yojan quitó (quedan 25): Actividad extensa (las dos variantes), Cliente no tiene dinero,
Gestión terceros, Incumplimiento aliado, Problema UM tercero, Requiere móvil
elite. La lista exacta, con el texto tal como está en OFS, está guardada en
`razones_ofs.json`. Se muestra en minúscula, pero se guarda el texto de OFS
para que el cruce compare igual.

## Enfoques considerados

1. **Página web gratis + base de datos privada (Supabase) — escogido por Yojan.**
   Funciona en cualquier celular, login propio, datos protegidos, costo cero
   dentro del plan gratis (500 MB de base, 1 GB de archivos). Hay que
   controlar el espacio de las fotos.
2. Microsoft Power Apps / Forms + aprobaciones: exige cuenta Microsoft por
   técnico y licencias de pago.
3. Google Forms + hoja de cálculo: rápido pero no obliga nada (sin registro
   aprobado, sin bloqueo de soportes); se puede volver a falsear.

## Cómo se construye (decisiones de Claude, Yojan las puede corregir)

- **Página:** una sola página web (HTML + JavaScript, sin servidor propio)
  publicada en GitHub Pages en el mismo usuario `yojanconectartv`, en un
  repositorio nuevo `razones-nodone`. Se instala en el celular como acceso
  directo (PWA).
- **Base de datos y archivos:** Supabase, plan gratis, en un proyecto a nombre
  de Yojan. Tablas: `usuarios`, `solicitudes`, `razones`; carpeta privada de
  archivos `soportes`.
- **Seguridad:** reglas de la base (RLS) para que:
  un técnico solo vea sus solicitudes; solo encargados aprobados vean la cola
  y el historial; solo Yojan apruebe registros; nadie sin sesión vea nada;
  las fotos solo se vean con enlaces temporales a encargados y al técnico dueño.
  El campo "autorizado por" lo pone la base con el usuario que tiene la sesión,
  no lo manda el celular, para que no se pueda falsificar.
- **Inicio de sesión:** con cédula y contraseña (por dentro se usa un correo
  interno tipo `<cédula>@razones.local`, sin enviar correos ni SMS, que
  cuestan). Si alguien olvida la contraseña, Yojan se la restablece desde su
  pantalla.
- **"La revisa X":** al abrir una solicitud se marca con nombre y hora; si en
  5 minutos no responde, la marca se libera.
- **Fotos:** se reducen en el celular antes de subir (máx. ~300 KB cada una).
  Las grabaciones de llamada se aceptan como audio hasta 5 MB. Con ~40
  solicitudes diarias da para varios meses dentro del plan gratis.
- **Pruebas:** la lógica (validaciones, cruce con OFS) con pruebas
  automáticas; las reglas de seguridad probadas con usuarios de prueba de cada
  rol antes de entregar.

## Lo que necesita Yojan

- Crear la cuenta gratis en Supabase con su correo (la contraseña la pone él;
  Claude no escribe contraseñas). Después Claude configura todo.
- Avisar a supervisores, interventores, back office y técnicos que se registren.

## Pendiente de decidir con Yojan

1. ¿Quién marca la orden No completado en OFS, el técnico o el back office?
   ¿El técnico debe esperar la autorización de la app antes de cerrarla en OFS?
2. ¿Cuánto tiempo se guardan las fotos y grabaciones? Propuesta: 90 días,
   luego se borran los archivos y queda el registro de quién autorizó.

## Lo que se deja al constructor

Textos de error, orden de los campos dentro de lo ya diseñado, nombres de
tablas y columnas, cómo se reduce la foto, colores exactos (los del diseño).
