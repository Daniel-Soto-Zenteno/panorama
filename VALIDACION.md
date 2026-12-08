# Validación de la integración

## Criterios del proyecto y evidencia

| Criterio | Pruebas automáticas | Documentación |
| --- | --- | --- |
| 1. Flujo de datos (CRUD, filtros, mapa) | `test_design` (CRUD de moderador y filtros por zona y categoría), `test_map` (precio), `test_connected` (actividades recurrentes y lugares); en navegador: `test_map_legend_filters_and_shows_pins` y `test_user_registers_publishes_from_map_edits_and_deletes` | README, API.md |
| 2. Autenticación, roles y acceso | `test_design`, `test_communities`, `test_connected` (autoría, moderación, perfiles, guardados y reportes por cuenta, CSRF), `test_hardening` (límite de intentos); en navegador: `test_moderator_approves_and_regular_user_cannot_review` | README («Seguridad»), INFORME_IMPLEMENTACION.md |
| 3. Validación y errores | `test_connected` (coordenadas, ritmo), `test_communities` (imágenes, contraseñas), `test_map` (precios inválidos), `test_hardening` (errores JSON 404/405/403/500); en navegador: `test_login_errors_are_explained_and_throttled` | API.md («Errores») |
| 4. UX y diseño responsivo | En navegador: `test_mobile_legend_controls_and_touch_hint`, `test_nearby_explains_it_needs_https_over_local_network` y la ausencia de errores de JavaScript en todas las pruebas de interfaz | DESIGN.md, este documento («Navegador») |
| 5. Reproducibilidad | Integración continua en cada push: SQLite (Python 3.12 y 3.14), PostgreSQL 18, interfaz con Chromium, `makemigrations --check`, `node --check` | README («Ejecutar en Windows», «Ver la página en celulares»), `iniciar.ps1`, requirements fijados |
| 6. Respaldo y pruebas verificables | 50 pruebas repetibles con bases temporales, sin cuentas ni datos predefinidos; `test_demo` (datos de la demostración, repetibles antes de cada ensayo); `test_red` (acceso desde celulares) | Este documento, CLAUDE.md, README («Demostración») |

## Automatizada

50 pruebas: 43 de integración del servidor y 7 de interfaz con navegador. Las del servidor pasan con SQLite (`config.settings_local`) y, en la integración continua, con PostgreSQL 18 y `config.settings` en modo producción (`DEBUG=False`, cookies seguras). Se cubren sesión y rotación CSRF, registro y validación de contraseña, propuestas y moderación, comunidades, autoría, comentarios persistentes, perfiles por cuenta, guardados idempotentes y aislados, reportes exclusivos de moderador, validación de coordenadas y ritmo, actividades recurrentes y lugares de encuentro, imágenes válidas/inválidas y privacidad de imágenes pendientes; precio de las publicaciones (gratis, con valor, por confirmar y valores inválidos) y datos de ejemplo con fecha (`test_map.py`); errores de la API en JSON, fallo de CSRF con reintento, límite de intentos de inicio de sesión por usuario y por IP, vencimiento del bloqueo y límite de registro (`test_hardening.py`); cuentas y casos de la demostración, que solo se crean con `DEBUG=True` y vuelven a su estado inicial al repetir el comando (`test_demo.py`); direcciones que `iniciar.ps1 -EnRed` agrega a los hosts permitidos: solo IPv4 privadas, nunca comodines, nombres ni direcciones públicas (`test_red.py`). Se comprobó Django y que no haya cambios de modelos pendientes de migración. Sintaxis JavaScript verificada con Node.

Pruebas de interfaz (`test_e2e.py`, Playwright con Chromium): el servidor de pruebas de Django sirve la aplicación real sobre una base temporal con los ejemplos de `seed_design`, y un navegador sin interfaz la recorre:

1. Mapa: pines visibles; la leyenda «Deportes» deja 3 publicaciones y al pulsarla otra vez vuelve el total.
2. Ciclo de una vecina: clic derecho en el mapa → «Publicar en este punto» → crear cuenta → formulario con las coordenadas del punto → envío con fecha, lugar y precio (queda pendiente, con sus datos en la base) → edición desde el detalle (vuelve a revisión) → eliminación confirmando el aviso.
3. Roles: una cuenta común no ve «Revisar contenido»; la moderadora aprueba una propuesta desde su panel y luego cualquier visitante la ve.
4. Errores: la contraseña equivocada muestra «Usuario o contraseña incorrectos.» y el sexto intento muestra «Demasiados intentos…» (429) sin cerrar ni bloquear el formulario.
5. Móvil (390 × 844, táctil): leyenda en la fila de los botones del mapa y sobre el panel, «Ver toda la zona» con nombre accesible, filtro por leyenda y consejo de mantener presionado solo en la primera visita.
6. Celular por la red local: sin conexión segura (http por la IP del computador), «Cerca de mí» explica que necesita https y el filtro sigue midiendo desde el centro de la ciudad.
7. Demostración: con `preparar_demo`, la moderadora ve en su panel la propuesta, la comunidad y el reporte pendientes; la cuenta común ve su guardado y la conversación de ejemplo.

Cada prueba falla si la página lanza un error de JavaScript o si pide algo a internet: solo responde el servidor de pruebas y las teselas de OpenStreetMap se reemplazan por una imagen vacía. Así se comprueba que la página funciona sin conexión (Leaflet y la fuente vienen en `frontend/vendor/`). El servidor de pruebas atiende una solicitud a la vez: con SQLite en memoria sus hilos compartirían una sola conexión, y las solicitudes en paralelo de la interfaz perdían la sesión de forma intermitente (problema del entorno de prueba, no de la aplicación). Tres ejecuciones seguidas pasaron, en unos 7 segundos cada una.

Sin Playwright instalado, las 7 pruebas de interfaz se omiten y el resto de la suite pasa igual. En la integración continua (`PANORAMA_E2E=1`) su ausencia es un error.

La suite usa bases y directorios temporales. No depende de los ejemplos del entorno local ni de cuentas predefinidas.

Integración continua: `.github/workflows/ci.yml` ejecuta en cada push la suite con SQLite (Python 3.12 y 3.14) y con PostgreSQL 18, las pruebas de interfaz con Chromium, `makemigrations --check` y `node --check`. Ejecución en GitHub del commit `a10d259` (diciembre de 2026): las tres tareas pasaron (SQLite con Python 3.12, SQLite con Python 3.14 y PostgreSQL 18), https://github.com/Daniel-Soto-Zenteno/panorama/actions/runs/47962617799.

La primera ejecución (`f1155e3`) falló solo con PostgreSQL: 5 pruebas de `test_connected.py` terminaban con «connection already closed». La causa estaba en la prueba, no en la aplicación: `response.close()` sobre un `FileResponse` emitía `request_finished` y `close_old_connections` cerraba la conexión de la transacción de prueba (en SQLite en memoria no tiene efecto). Se corrigió cerrando la respuesta sin esa señal y se verificó también contra un PostgreSQL 18 local antes de volver a subir.

`manage.py check --deploy` con `DEBUG=False`: sin errores. Quedan solo las advertencias de HSTS (`SECURE_HSTS_INCLUDE_SUBDOMAINS`, `SECURE_HSTS_PRELOAD`), que dependen del dominio y se activan por variables de entorno.

## Navegador

### Mapa (diciembre de 2026)

Con Chrome sin interfaz sobre una base temporal con `seed_design`: carga sin «Buscar en esta zona» visible; pines agrupados según su caja en pantalla; al tocar un grupo se acerca sin dejar pines bajo el panel; tarjeta emergente del pin con categoría, «Destacada», «Hoy», «Gratis», «Ver detalle» y «Cómo llegar»; leyenda que filtra por categoría (3 resultados en Deportes); filtros «Solo gratis» y «Próximos 7 días»; clic derecho → «Publicar en este punto» → formulario con coordenadas y ciudad; envío con precio y lugar guardado como pendiente (`price: 3000`). Sin errores de JavaScript.

### Mapa en móvil (diciembre de 2026)

Chrome sin interfaz a 390 × 844 con pantalla táctil emulada (`pointer: coarse`), perfil nuevo. La leyenda queda en una fila desplazable bajo los filtros, a la misma altura que «Ver toda la zona» (solo icono, con nombre accesible) y «Cerca de mí», y sin cruzarse con el panel inferior. El texto de zoom se mantiene sobre el panel, tanto abierto como plegado. Al tocar «Deportes» se muestran 3 resultados (`aria-pressed=true`). El consejo «mantén presionado el mapa para publicar» aparece solo en la primera visita. En escritorio, la leyenda y los botones del mapa siguen igual. Sin errores de JavaScript.

### Integración inicial

1. Escritorio: registro, creación de propuesta con punto elegido en el mapa, edición de perfil, comentario y guardado persistidos. Evidencia REA ev_17eedb9d00bd0f3745985131236d19e9167ca8b6d4d20a5e6881c5d05248971e. Sin page-errors.
2. Nueva sesión móvil a 390 × 844: acceso a la misma cuenta, recuperación del nombre visible, biografía, post, comentario y guardado; creación de comunidad pendiente. Evidencia ev_ac6ba6f8afc99d65325e6ed58d028e8ceb2de99e9585e8379835ae9b2b3ab228. Sin page-errors.
3. Moderador: se aprobó y destacó la propuesta y se envió un reporte; la cola se observó en ev_380a1af3243709b34341a63743185a6c6df3199567140fe041e5fa3aaae2c927. Sin page-errors en esa observación.
4. Moderador: resolución del reporte y aprobación de la comunidad; cola sin propuestas pendientes al finalizar. Evidencia ev_7a4cc193f93b61061979799a05c540b93ea1f5b9b32e94ba1983143b9a90dc75. Sin page-errors.

Un escenario largo de moderación se interrumpió tras enviar el reporte. Se comprobó el resto mediante los escenarios acotados 3 y 4, sin interpretar la interrupción como una validación completa.

Las cuentas, post, comentario, guardado, reporte y comunidad temporales se eliminaron al finalizar. Permanecen los siete ejemplos anteriores, identificados como ficticios; no se suben a GitHub porque la base local está ignorada.

## Límites

La suite completa pasa con PostgreSQL 18 en la integración continua (servicio efímero) y en una instalación local de desarrollo; no se probó contra un servidor PostgreSQL de producción. No se realizó despliegue público. La subida y privacidad de imágenes se probaron en el servidor; no se automatizó un selector de archivos con una fotografía real del usuario. Sin internet la página funciona, pero el mapa se ve sin fondo: las teselas vienen de OpenStreetMap. «Cómo llegar» abre OpenStreetMap y también necesita conexión.

### Demostración sin internet (diciembre de 2026)

`iniciar.ps1 -Demo` en Windows: base demo.sqlite3 creada desde cero, cuentas impresas en la consola y `design.sqlite3` sin cambios. La página no enlaza ningún recurso externo; Leaflet, su CSS y la fuente se sirven desde el proyecto (200). Inicio de sesión de `moderadora` con `is_admin: true` y una propuesta pendiente visible. En Chrome con todo pedido externo bloqueado: misma interfaz, fuente DM Sans cargada, pines, leyenda y lista; el mapa sin fondo; sin errores de JavaScript.

### Acceso desde la red local (diciembre de 2026)

`iniciar.ps1 -EnRed -Puerto 8012` en Windows con una red cableada marcada como Pública: el script detectó la IP del computador, mostró la dirección para el celular y advirtió que la red es Pública. Desde el propio computador, por esa IP: página 200, `/api/session/` en JSON y un inicio de sesión con CSRF respondido con 401 por credenciales (no 403 por CSRF). Un encabezado Host ajeno recibe 400. No se probó todavía con un celular físico ni en la red de la sala: depende del firewall y de si la red aísla a los equipos (ver README, «Ver la página en celulares»).

Para repetir: .venv/Scripts/python.exe backend/manage.py test core --settings=config.settings_local. Para incluir las pruebas de interfaz, instala antes requirements-e2e.txt (ver README).
