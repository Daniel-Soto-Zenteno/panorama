# Contexto Integral del Proyecto: Panorama

## 1. Visión y Propósito de la Aplicación Web
- **Panorama** es una plataforma web comunitaria para descubrir, publicar y conversar sobre actividades y lugares de encuentro en **Puerto Montt** y **Puerto Varas**, con filtros por zona y categoría, mapa interactivo (Leaflet) y moderación.
- Cualquier usuario registrado puede publicar; sus publicaciones quedan **pendientes** hasta que un moderador (`is_staff`/`is_superuser`) las aprueba. Los usuarios también pueden crear comunidades, comentar, guardar publicaciones, editar su perfil y reportar contenido.
- El objetivo es llevar la aplicación web a un estado funcional, estable, mantenible y listo para operar y presentarse de forma integral.

## 2. Arquitectura y Stack Tecnológico
- **Backend:** Django 6.1.3, Python 3.12 o superior (lo exige Django 6.1), `python-dotenv`, Pillow (procesamiento de imágenes), PostgreSQL (`psycopg2-binary`).
- **Frontend:** SPA en JavaScript vanilla servida por Django. `index.html` carga **solo** Leaflet 1.9.4 y la fuente DM Sans desde `frontend/vendor/` (sin CDN: la página funciona sin internet, salvo las teselas del mapa) y `js/panorama.js`, con `css/panorama.css`; ambos versionados con `?v={{ asset_version }}` (mtime calculado en la vista `home`).
- **Estructura del repositorio (raíz de `panorama`):**
  - `backend/config/`: `settings.py` (PostgreSQL), `settings_local.py` (SQLite `design.sqlite3`, `DEBUG=True`, `SECRET_KEY` autogenerada en `.local-secret-key`, `ALLOWED_HOSTS` + IPv4 privadas de `PANORAMA_HOSTS` filtradas por `red.py`), `urls.py` (`admin/` + `core.urls`), `wsgi.py`, `asgi.py`.
  - `backend/core/`: `models.py`, `views.py`, `urls.py`, `admin.py`, `errors.py` (errores JSON de la API y vista de fallo CSRF), `throttle.py` (límite de intentos), migraciones `0001`–`0007`, comando `management/commands/seed_design.py` y pruebas (`tests.py`, `test_design.py`, `test_communities.py`, `test_connected.py`, `test_map.py`, `test_hardening.py`, `test_demo.py`, `test_red.py`, `test_e2e.py` con navegador).
  - `backend/requirements.txt` (producción/PostgreSQL), `requirements-local.txt` (desarrollo local con SQLite) y `requirements-e2e.txt` (lo local más Playwright, para las pruebas de interfaz).
  - `frontend/`: `index.html`, `css/panorama.css`, `js/panorama.js`, `assets/icon.svg`, `vendor/` (Leaflet y DM Sans con sus licencias; origen y versiones en `vendor/README.md`).
  - Documentación: `README.md`, `API.md`, `DESIGN.md`, `INFORME_IMPLEMENTACION.md`, `VALIDACION.md`.
  - Scripts: `iniciar.ps1` (crea `.venv`, instala `requirements-local.txt`, migra y levanta `runserver` en `127.0.0.1:8011` con `config.settings_local`; `-ConEjemplos` ejecuta `seed_design`; `-Demo` recrea `backend/demo.sqlite3` y ejecuta `preparar_demo`; `-EnRed` escucha en `0.0.0.0` y pasa las IP del computador en `PANORAMA_HOSTS`, solo mientras corre) e `iniciar-diseno.ps1` (atajo de `iniciar.ps1 -ConEjemplos`).
  - `.env` (local, excluido), `.env.example`, `.gitignore`.
  - `.github/workflows/ci.yml`: GitHub Actions con pruebas en SQLite (Python 3.12 y 3.14), PostgreSQL 18 e interfaz con Chromium (`PANORAMA_E2E=1`), `makemigrations --check` y `node --check`.
- **Mapa (`panorama.js`):**
  - Pines con el color de su categoría (`CATEGORIES[...].color`).
  - Los pines se agrupan cuando sus cajas en pantalla se tocarían (las destacadas son etiquetas anchas).
  - Anillo pulsante para los eventos de hoy. Los eventos pasados no se muestran en el mapa.
  - Al tocar un pin se abre una tarjeta emergente con etiquetas de fecha y precio, «Ver detalle» y «Cómo llegar» (OpenStreetMap).
  - Leyenda por categoría con conteo, que filtra al pulsarla.
  - «Cerca de mí» (geolocalización del navegador; el filtro de radio pasa a medirse desde tu ubicación). Sin contexto seguro (http por la IP de la red local) avisa que necesita https, porque el navegador no entrega la ubicación.
  - Clic derecho o mantener presionado en el mapa permite publicar en ese punto.
  - Sección «Imperdibles»: destacadas y eventos de los próximos 7 días.
  - Filtros «Próximos 7 días» y «Solo gratis».
  - En móvil (`max-width: 680px`): la leyenda es una fila desplazable bajo los filtros; «Ver toda la zona» se muestra solo como icono; el texto de zoom queda sobre el panel inferior. En pantallas táctiles, el consejo de mantener presionado aparece una vez (`localStorage` `panorama.hint.longpress`).
- **Archivos heredados no usados por `index.html`:** `frontend/js/main.js`, `frontend/js/map.js` y `frontend/css/styles.css`. No modificarlos pensando que afectan la interfaz actual.

## 3. Modelo de Datos (`core/models.py`)
### `Actividad` (publicación)
- **Zonas (`TextChoices`):** `"puerto-montt"` y `"puerto-varas"`.
- **Categorías (`TextChoices`):** `"Deportes"`, `"Cultura"`, `"Ferias y Comunidad"`, `"Aire libre"`.
- **Campos:** `titulo` (150), `categoria` (default `FERIAS`), `zona` (default `PUERTO_MONTT`), `latitud`, `longitud`, `todo_el_ano` (default `False`), `horario` (120, blank), `fecha_hora` (null), `descripcion`, `destacado`, `comunidad` (FK `Comunidad`, `SET_NULL`, `related_name="publicaciones"`), `imagen` (`FileField`, `publicaciones/%Y/%m/`), `estado` (`published`/`pending`/`rejected`, default `published`), `ritmo` (`active`/`calm`, default `calm`), `tipo` (`event`/`place`, default `event`), `lugar` (150, blank), `precio` (`PositiveIntegerField`, null: `None` = por confirmar, `0` = gratis), `es_ejemplo` (datos ficticios de `seed_design`).
- Auditoría: `creado_por` (FK usuario, `SET_NULL`, `related_name="actividades_creadas"`), `creado_en`, `actualizado_en`.
- Ordenamiento: `["-destacado", "fecha_hora", "-creado_en"]`.

### Otros modelos
- `Comunidad`: `nombre` (80, único), `categoria`, `descripcion` (1200), `creado_por`, `aprobado`, `rechazada`, `creado_en`.
- `Conversacion` (comentarios): `actividad` (CASCADE, `related_name="comentarios"`), `autor`, `texto` (2000), `creado_en`.
- `Perfil`: `usuario` (OneToOne, `related_name="perfil"`), `nombre` (40), `biografia` (180). Se crea con `get_or_create` al consultar la sesión.
- `Guardado`: `usuario` + `actividad`, con restricción única `guardado_unico_por_usuario`.
- `Reporte`: `actividad`, `autor`, `motivo` (60), `detalle` (500), `resuelto`, `creado_en`.

## 4. Endpoints y Contrato de la API (`core/urls.py` y `core/views.py`)
Todas las respuestas son JSON; los errores tienen la forma `{"error": "..."}`, también los 404, 405 y CSRF que genera Django bajo `/api/` (`core.errors.ApiJsonErrorsMiddleware`). Un fallo de CSRF agrega `"code": "csrf"` y el cliente (`api()` en `panorama.js`) renueva el token y reintenta una vez. "Moderador" = `is_staff` o `is_superuser` (función `admin(user)`).

**Visibilidad (`visible_posts`)**: el moderador ve todo; los demás ven publicaciones `published` sin comunidad o de comunidad aprobada, y un usuario autenticado además ve las suyas.

- `GET /` -> `index.html`.
- `GET /api/csrf/` -> `{"csrfToken": ...}`.
- `GET /api/session/` -> `authenticated`, `username`, `user_id`, `display_name`, `bio`, `is_admin`.
- `POST /api/login/` -> `400` JSON inválido, `401` credenciales inválidas, `429` con `Retry-After` tras 5 fallos por IP y usuario o 20 por IP en 15 minutos; responde como `/api/session/`.
- `POST /api/register/` -> crea usuario (validadores de contraseña de Django), inicia sesión; `400` si es inválido o el nombre ya existe; `429` tras 10 intentos por IP en una hora.
- `POST /api/logout/`.
- `GET /api/activities/` -> publicaciones visibles; filtros `?zone=` y `?category=` (ignora `"all"`).
- `POST /api/activities/` -> cualquier usuario autenticado (`401` sin sesión, `400` datos inválidos, `201` al crear). Si no es moderador: `estado="pending"` y `destacado=False` forzados.
- `PUT / PATCH / DELETE /api/activities/<id>/` -> autor o moderador (`401`, `403`, `404`, `400`). Al editar, un no moderador vuelve a `pending`. Acepta `remove_image` (bool).
- `GET / POST /api/activities/<id>/image/` -> sirve la imagen (respetando visibilidad) / sube imagen (`image`, multipart; JPG/PNG/WebP, ≤ 5 MB, ≤ 25 MP; se normaliza a JPEG ≤ 1800 px). Subida de no moderador -> `pending`.
- `GET / POST /api/activities/<id>/comments/` -> lista / crea comentario (`text`, 1–2000).
- `DELETE /api/comments/<id>/` -> autor o moderador.
- `GET / POST /api/communities/` -> lista (aprobadas + propias; todas para moderador) / crea (`name` 3–80, `category`, `description` ≤ 1200). Las de moderador nacen aprobadas.
- `POST /api/communities/<id>/moderate/` -> solo moderador; `approved` (bool) y `rejected` (bool opcional).
- `GET / PATCH /api/profile/` -> `name` (2–40), `bio` (≤ 180). No permite cambiar `username` ni roles.
- `GET /api/saved/` -> `{"saved": [ids]}`; `POST / DELETE /api/saved/<id>/`.
- `POST /api/reports/` -> `post_id`, `reason` (una de `REPORT_REASONS`), `text` (≤ 500); no duplica reportes abiertos del mismo autor. `GET /api/reports/` y `PATCH /api/reports/<id>/` (`{"resolved": true}`) solo moderador.

**Serialización de `Actividad` (claves en inglés):** `id`, `title`, `category`, `zone`, `lat`, `lng`, `all_year`, `schedule`, `date`, `description`, `featured`, `status`, `community_id`, `community_name`, `image_url`, `author`, `author_name`, `author_id`, `comments_count`, `pace`, `place`, `kind`, `price`, `example`, `created_at`, `can_edit`.

**Convención de nombres:** español en base de datos/modelos (`titulo`, `zona`, `ritmo`, `tipo`, `lugar`…); inglés en el JSON (`title`, `zone`, `pace`, `kind`, `place`…).

## 5. Seguridad, Validaciones y Configuración de Entorno
- Validación centralizada en `update_post` (`views.py`):
  - JSON malformado o que no sea objeto -> `400`.
  - `title` recortado, 1–150 caracteres; `description` ≤ 10000; `schedule` ≤ 120.
  - `category` y `zone` validadas contra `Actividad.Categoria.values` / `Actividad.Zona.values`.
  - `lat`/`lng` convertidas a `float` y dentro de `[-90, 90]` / `[-180, 180]`.
  - `community_id` debe ser una comunidad aprobada con la misma categoría.
  - `all_year` debe ser `bool`; si es `True`, `fecha_hora = None`; si no, `date` se parsea con `parse_datetime` (`400` si es inválida) y se hace *aware*.
  - `kind` en `event`/`place`; un `place` exige `all_year=True`. `pace` en `active`/`calm`; `place` ≤ 150.
  - `price`: `null` o entero (no booleano) entre 0 y `MAX_PRICE` (10.000.000); `0` = gratis.
  - Solo el moderador puede fijar `featured` y `status`.
- CSRF y sesiones de Django en todos los endpoints de escritura (el token rota al iniciar sesión). `CSRF_FAILURE_VIEW = "core.errors.csrf_failure"`.
- Límite de intentos (`core/throttle.py`): usa la caché de Django y la IP de `REMOTE_ADDR` (no `X-Forwarded-For`). Con la caché por defecto el conteo es por proceso.
- Producción: `SECURE_COOKIES` (por defecto `not DEBUG`) activa `SESSION_COOKIE_SECURE` y `CSRF_COOKIE_SECURE`; `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS`, `SECURE_HSTS_INCLUDE_SUBDOMAINS` y `CSRF_TRUSTED_ORIGINS` se activan por `.env`. `settings_local.py` las desactiva (http local). `MAILERS` usa consola con `DEBUG` y SMTP en producción (`EMAIL_BACKEND`). `check --deploy` sin errores.
- `settings.py`: `load_dotenv()` + lector manual de `backend/.env`; base PostgreSQL desde `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`; `LANGUAGE_CODE="es-cl"`, `TIME_ZONE="America/Santiago"`, `STATIC_URL="/static/"`, `STATICFILES_DIRS=[PROJECT_ROOT/"frontend"]`, `MEDIA_ROOT=BASE_DIR/"media"`, `SECURE_REFERRER_POLICY="strict-origin-when-cross-origin"`.
- `.gitignore` excluye `.env`, `.env.*` (salvo `.env.example`), `.venv/`, `backend/media/`, `*.sqlite3` y `.local-secret-key`.

## 6. Desarrollo y Pruebas
- Arranque rápido local (SQLite): `./iniciar.ps1` o `./iniciar.ps1 -ConEjemplos`. Este último carga 7 actividades ficticias habituales y 3 eventos ficticios con fecha relativa a hoy (hoy, mañana y en 4 días) y precios de ejemplo, todos con `es_ejemplo=True`. URL: `http://127.0.0.1:8011`.
- Demostración: `./iniciar.ps1 -Demo` usa `PANORAMA_SQLITE=demo.sqlite3` (leída en `settings_local.py`), borra y recrea esa base y ejecuta `preparar_demo` (ejemplos + cuentas `moderadora`, `camila`, `tomas` con contraseña `Panorama-2026`, una propuesta, una comunidad y un reporte pendientes). `preparar_demo` solo corre con `DEBUG=True` y es repetible: devuelve cada caso a su estado inicial. Nunca debe correr contra una base real.
- Celulares: `./iniciar.ps1 -Demo -EnRed` muestra `http://<IP>:8011` para abrir desde la misma red. Solo IPv4 privadas entran a `ALLOWED_HOSTS` (nunca `*`). Requiere permitir Python en el firewall (red Privada); en la sala, si la red aísla a los equipos, usar una zona wifi.
- Pruebas: `python backend/manage.py test core --settings=config.settings_local` (50 pruebas: 43 del servidor y 7 de interfaz). GitHub Actions las corre en cada push, también contra PostgreSQL.
- Pruebas de interfaz (`core/test_e2e.py`, etiqueta `e2e`): Playwright sobre `StaticLiveServerTestCase` con los ejemplos de `seed_design`. Se omiten si Playwright no está instalado (`requirements-e2e.txt`). Usan Chromium de Playwright o, si falta, Google Chrome. Bloquean todo pedido fuera del servidor de pruebas (fallan si la página pide algo a internet). El servidor de pruebas es de un solo hilo a propósito: con SQLite en memoria los hilos comparten conexión y se perdían sesiones. Si cambias textos, ids o flujos de la interfaz, actualiza estas pruebas. Cada prueba falla ante cualquier error de JavaScript.
- `VALIDACION.md` relaciona cada criterio del proyecto con sus pruebas; mantenla al día al agregar pruebas.
- `iniciar.ps1` verifica que `.venv` use Python 3.12 o superior antes de instalar.
- Dependencias: `requirements-local.txt` debe tener las mismas versiones fijadas que `backend/requirements.txt`, salvo `psycopg2-binary`. Si actualizas una, actualiza ambas. Guarda los dos archivos en UTF-8.

## 7. Historial de Problemas Resueltos
- Ajuste de rutas de archivos estáticos y configuración de plantillas.
- Resolución de errores `403` en la carga de capas del mapa y políticas de referrer.
- Corrección del error `id is not defined` en el frontend heredado (`main.js`).
- Alineación de `all_year` (`default=False`), `schedule` y `date` entre modelo, endpoints y cliente.
- Paso de catálogo solo-administrador a plataforma comunitaria con moderación, comunidades, comentarios, imágenes, perfiles, guardados y reportes (migraciones `0003`–`0006`).
- Mapa inspirado en patrones de plancity.cl: colores y leyenda por categoría, etiquetas de fecha y precio, «Imperdibles», «Cerca de mí» y publicar desde un punto del mapa (migración `0007_actividad_precio`).
- Endurecimiento: errores JSON en toda la API, renovación automática de CSRF, límite de intentos de inicio de sesión y registro, cookies seguras en producción, versión de Python corregida a 3.12+, límites de los formularios igualados con la API e integración continua.

## 8. Cómo Trabajar en el Proyecto
- Mantén la coherencia con los modelos, el contrato JSON de la API y la estructura `backend/` + `frontend/`. Los cambios de interfaz van en `frontend/js/panorama.js` y `frontend/css/panorama.css`.
- Respeta las reglas de visibilidad y moderación (`visible_posts`, `admin(user)`, estado `pending` para no moderadores) en cualquier endpoint nuevo.
- Al proponer cambios en código, explica brevemente qué archivo se modifica, por qué es necesario y cómo impacta al resto de la aplicación web.
- Prioriza soluciones limpias, seguras, compatibles con Django 6.1 y PostgreSQL, y fáciles de probar en local; acompaña los cambios de backend con pruebas en `core/test_*.py`.
- Responde en español de forma clara, técnica y práctica.
- No toques ni modifiques el `.env`; solo puedes trabajar sobre el `.env.example`.
