# Panorama

Aplicación web comunitaria para Puerto Montt y Puerto Varas. El diseño aprobado de la maqueta HTML está integrado con el backend Django del proyecto: mapa, publicaciones independientes o en comunidades, cuentas, perfiles, comentarios, guardados e imágenes opcionales, con revisión del equipo moderador.

## Ejecutar en Windows

Desde la carpeta del repositorio, en PowerShell:

```powershell
.\iniciar.ps1
```

Abrir http://127.0.0.1:8011. Se necesita Python 3.12 o superior (lo exige Django 6.1) e internet para instalar las dependencias la primera vez. Después la página funciona sin conexión: Leaflet y la fuente vienen en `frontend/vendor/`; sin internet solo falta el fondo del mapa (las teselas de OpenStreetMap). El entorno local usa SQLite y conserva los datos entre reinicios. No crea cuentas ni publicaciones por defecto.

Para cargar ejemplos ficticios opcionales:

```powershell
.\iniciar.ps1 -ConEjemplos
```

### Demostración

```powershell
.\iniciar.ps1 -Demo
```

Prepara una base aparte (`backend/demo.sqlite3`), **desde cero en cada arranque**, con los ejemplos y estas cuentas ficticias (contraseña `Panorama-2026`):

| Usuario | Rol | Para mostrar |
| --- | --- | --- |
| `moderadora` | Moderadora | Revisar contenido: aprobar la propuesta «Taller de huerto urbano», la comunidad «Fotografía» y resolver un reporte |
| `camila` | Cuenta común | Perfil, un guardado y la conversación de «Concierto al atardecer» |
| `tomas` | Cuenta común | Autor de las propuestas pendientes |

Tu base de trabajo (`design.sqlite3`) no se toca. Para volver al estado inicial después de un ensayo, detén el servidor y vuelve a ejecutar `.\iniciar.ps1 -Demo`. El comando `preparar_demo` solo corre con `DEBUG=True`, porque crea cuentas con una contraseña conocida.

### Ver la página en celulares

```powershell
.\iniciar.ps1 -Demo -EnRed
```

`-EnRed` (combinable con `-Demo` o `-ConEjemplos`) abre el servidor a la red local y muestra la dirección para el celular, por ejemplo `http://192.168.1.10:8011`. Cualquier celular conectado a **la misma red** que el computador puede abrirla, varios a la vez. La IP se detecta en cada arranque y solo se permite mientras corre el script.

- Conecta el computador a la red (o activa la zona wifi) **antes** de ejecutar el script.
- La primera vez Windows pregunta por el firewall: permite el acceso en **redes privadas**. Si el script advierte que la red es Pública, cámbiala a Privada en Configuración → Red e Internet → propiedades de la red.
- «Cerca de mí» no funciona desde el celular: los navegadores solo entregan la ubicación con https. La página lo explica al pulsarlo; muéstralo desde el computador.
- Úsalo solo en redes de confianza: cualquiera en la red puede abrir la página, y las cuentas de demostración tienen una contraseña conocida.
- **En la sala o en redes de instituciones** suele estar activado el aislamiento de clientes: los equipos navegan, pero no se ven entre sí, y el celular no carga la página. Plan B: conectar el computador y los celulares a la zona wifi de un celular, o activar la zona con cobertura inalámbrica de Windows (Configuración → Red e Internet) y conectar los celulares a ella. Pruébalo antes del día de la presentación. Sin internet solo falta el fondo del mapa.

Si prefieres ejecutar los pasos manualmente:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-local.txt
.\.venv\Scripts\python.exe backend/manage.py migrate --settings=config.settings_local
.\.venv\Scripts\python.exe backend/manage.py runserver 127.0.0.1:8011 --settings=config.settings_local
```

## Cuentas y moderación

Crear cuenta desde el botón de perfil o al intentar publicar, comentar o guardar. El acceso usa usuario y contraseña. La definición de autenticación con RUT sigue pendiente.

Para crear una cuenta moderadora propia:

```powershell
.\.venv\Scripts\python.exe backend/manage.py createsuperuser --settings=config.settings_local
```

Después inicia sesión en la web. En Tu perfil → Revisar contenido puedes aprobar, destacar o rechazar propuestas, aprobar comunidades y resolver reportes. Los usuarios normales no tienen acceso a estas operaciones, aunque modifiquen el navegador o llamen directamente a la API.

## Funciones

- Mapa de fondo y panel flotante, recogible y adaptable a teléfono.
- Pines con el color de su categoría, agrupados cuando se tocarían en pantalla; anillo para los eventos de hoy. Los eventos pasados no se muestran en el mapa.
- Tarjeta al tocar un pin con fecha, precio, «Ver detalle» y «Cómo llegar» (OpenStreetMap).
- Leyenda por categoría con conteo, que filtra al pulsarla; «Cerca de mí» con la ubicación del navegador.
- Publicar en un punto con clic derecho o manteniendo presionado el mapa.
- «Imperdibles»: destacadas y eventos de los próximos 7 días. Etiquetas «Hoy», «Mañana», «Faltan N días», «Gratis» y precio.
- Comunidades por intereses y publicaciones independientes.
- Eventos con fecha, actividades recurrentes por horario y lugares de encuentro.
- Filtros de ciudad, interés, fecha (hoy, fin de semana, próximos 7 días), ritmo, precio (solo gratis), distancia y tipo de publicación.
- Perfil, comentarios y guardados persistentes por cuenta.
- Imagen opcional del autor; no hay fotos automáticas. Validación, reducción y conversión a JPEG en el servidor.
- Reportes y revisión con permisos de moderador.

No hay confirmación de asistencia ni votos simulados. Los ejemplos se identifican en la interfaz.

## PostgreSQL del equipo

La configuración original sigue en config.settings. Copia .env.example a .env y configura tu SECRET_KEY y las credenciales de PostgreSQL. Instala backend/requirements.txt y aplica las migraciones usando ese entorno:

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe backend/manage.py migrate --settings=config.settings
.\.venv\Scripts\python.exe backend/manage.py runserver 127.0.0.1:8011 --settings=config.settings
```

Las dependencias usan Django 6.1.3; requirements-local.txt y backend/requirements.txt fijan las mismas versiones (el segundo agrega el driver de PostgreSQL). Las migraciones añaden campos y tablas; conservan Actividad, sus datos originales y el modo recurrente por horario. La integración continua (GitHub Actions) ejecuta todas las pruebas también contra PostgreSQL 18.

## Validar

```powershell
.\.venv\Scripts\python.exe backend/manage.py test core --settings=config.settings_local
.\.venv\Scripts\python.exe backend/manage.py check --settings=config.settings_local
```

50 pruebas: 43 de integración del servidor y 7 de interfaz con navegador. Véase [VALIDACION.md](VALIDACION.md), que relaciona cada criterio del proyecto con sus pruebas. En cada push, GitHub Actions ([.github/workflows/ci.yml](.github/workflows/ci.yml)) ejecuta la suite con SQLite en Python 3.12 y 3.14 y con PostgreSQL 18, corre las pruebas de interfaz con Chromium, revisa que no falten migraciones y verifica la sintaxis del JavaScript.

### Pruebas de interfaz

Recorren la aplicación en un navegador real (Playwright): mapa y leyenda, registro y publicación desde un punto del mapa, edición y borrado, moderación, errores de inicio de sesión, vista móvil y las cuentas de la demostración. Usan una base temporal y bloquean todo pedido a internet, así que comprueban también que la página funciona sin conexión.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-e2e.txt
.\.venv\Scripts\python.exe -m playwright install chromium   # opcional si tienes Google Chrome
.\.venv\Scripts\python.exe backend/manage.py test core.test_e2e --settings=config.settings_local
```

Sin Playwright instalado se omiten y el resto de la suite pasa igual.

## Seguridad

- Roles verificados en el servidor: solo el equipo moderador publica directo, destaca, aprueba o resuelve reportes.
- Límite de intentos: 5 fallos de inicio de sesión por IP y usuario, o 20 por IP, bloquean 15 minutos (respuesta 429 con Retry-After). El registro admite 10 intentos por IP por hora. Con la caché por defecto el conteo es por proceso; con varios procesos conviene una caché compartida.
- Errores de la API siempre en JSON, incluidos 404, 405 y fallos de CSRF. Si el token CSRF vence, la interfaz lo renueva y reintenta sola.
- Producción: con DEBUG=False las cookies de sesión y CSRF solo viajan por HTTPS. La redirección a HTTPS, HSTS y los orígenes de confianza se activan con variables del .env (ver .env.example). `manage.py check --deploy` queda sin errores.

## Para continuar y elaborar el informe

- [INFORME_IMPLEMENTACION.md](INFORME_IMPLEMENTACION.md): arquitectura, funciones, permisos, decisiones y límites verificados.
- [API.md](API.md): rutas y contratos principales.
- [DESIGN.md](DESIGN.md): diseño activo y archivos que lo implementan.

El frontend activo es frontend/index.html, frontend/css/panorama.css y frontend/js/panorama.js. Los archivos originales styles.css, map.js y main.js se conservan como referencia; la nueva página no los carga.

Los datos de SQLite, las imágenes subidas, el entorno virtual, .env y la clave local están excluidos de Git. En otro equipo se crean la base y las cuentas mediante los pasos anteriores. No se comparten contraseñas en el repositorio.

## Créditos

Diseño inspirado en los patrones de exploración observados en AllTrails y organización comunitaria de Reddit; no se copian sus marcas, código o fotografías. Revisión visual con Unslop de Damir Sokolovsky (@heydamir), https://github.com/heydamir/unslop, CC BY 4.0. Mapa con Leaflet y OpenStreetMap; tipografía DM Sans. El backend continúa el trabajo original del repositorio Panorama.
