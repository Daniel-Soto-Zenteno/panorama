# Diseño integrado vigente

El diseño del HTML independiente se integra en Django manteniendo la composición elegida: mapa al fondo, panel flotante recogible, búsqueda en cabecera, filtros sobre el mapa y conversación dentro de cada publicación.

## Archivos activos

- frontend/index.html: plantilla, estructura y diálogos.
- frontend/css/panorama.css: estilos de escritorio y móvil.
- frontend/js/panorama.js: componentes de interfaz, mapa y consumo de API.
- frontend/assets/icon.svg: icono.
- backend/core/views.py: autenticación, perfiles, contenido y permisos.
- backend/core/models.py y migrations: persistencia.

Leaflet 1.9.4 y la fuente DM Sans se sirven desde frontend/vendor/, no desde internet: la página funciona sin conexión y solo pierde el fondo del mapa. Origen, versiones, licencias y hashes en frontend/vendor/README.md.

Las versiones previas de estilos y scripts no se cargan. Los archivos originales del compañero se conservan; no se sustituyen por una segunda aplicación de datos locales. La maqueta original sigue separada fuera de este repositorio.

## Comportamiento

Comunidades por intereses y posts independientes. Se distinguen eventos con fecha, actividades recurrentes por horario y lugares de encuentro. La lista conserva resultados a cualquier zoom. Ver lugar centra y acerca. Buscar en esta zona limita al encuadre visible.

### Mapa

- Todas las publicaciones visibles aparecen en el mapa, salvo los eventos que ya pasaron. Cada pin lleva el color de su categoría. Las destacadas son etiquetas con su título, para reconocerlas desde lejos.
- Los pines se agrupan cuando sus cajas en pantalla se tocarían (hasta el zoom 17). Un grupo que incluye una destacada se marca; al tocarlo, el mapa se acerca sin dejar pines bajo el panel lateral.
- Los eventos de hoy tienen un anillo que pulsa (sin animación si el sistema pide movimiento reducido). El texto sobre el mapa resume cuántos panoramas hay y cuántos son hoy.
- Al tocar un pin se abre una tarjeta con categoría, etiquetas («Destacada», «Hoy», «Mañana», «Faltan N días», «Gratis», precio o «Precio por confirmar»), lugar, horario, «Ver detalle» y «Cómo llegar» (OpenStreetMap).
- La leyenda muestra cada categoría con su conteo y filtra al pulsarla. «Imperdibles», al inicio de la lista, reúne las destacadas y los eventos de los próximos 7 días. Los filtros suman «Próximos 7 días» y «Solo gratis».
- «Cerca de mí» usa la ubicación del navegador; desde ahí se mide el filtro de radio. Sin https (un celular que entra por la IP de la red local) explica que necesita una conexión segura en vez de decir que no diste permiso. «Ver toda la zona» encuadra todos los pines que dejan visibles los filtros.
- Clic derecho, o mantener presionado en pantallas táctiles, sobre un punto del mapa abre «¿Pasa algo aquí?» con «Publicar en este punto»: el formulario llega con las coordenadas y la ciudad más cercana.
- El formulario de publicación pide lugar (texto libre) y precio: por confirmar, gratis o con valor en pesos.
- Móvil (hasta 680 px): la leyenda es una fila desplazable bajo los filtros, en la misma línea que «Ver toda la zona» (solo icono) y «Cerca de mí»; el texto del mapa queda sobre el panel inferior. La primera visita desde una pantalla táctil muestra una vez el consejo de mantener presionado para publicar.

Las imágenes son opcionales y se muestran solo cuando el autor adjunta una. Los comentarios, perfiles, guardados y propuestas vienen del servidor. El acceso a la revisión es exclusivo de moderadores y se comprueba también en la API. RUT pendiente, sin asistencia ni votos.

## Criterios visuales

DM Sans y fallback del sistema; superficies neutras, verde #356348, texto #243029 y secundario #5c685f. Metadatos de 12/13 px y cuerpo de 14/16 px. Margen de escritorio de 24 px y panel de 416 px, ajustado al ancho. En móvil una hoja deja visible parte del mapa y hay navegación inferior. Diálogos nativos, foco visible, teclado y movimiento reducido.

Se aplicó la revisión Unslop de Damir Sokolovsky (@heydamir), https://github.com/heydamir/unslop, CC BY 4.0. El mapa y el contenido comunitario aportan la riqueza visual; no se añaden portadas promocionales, fotos automáticas o decoración sin función.
