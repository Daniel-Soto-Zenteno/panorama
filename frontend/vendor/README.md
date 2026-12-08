# Bibliotecas incluidas

Se sirven desde el propio proyecto para que la página funcione sin internet (solo el fondo del mapa, las teselas de OpenStreetMap, necesita conexión).

| Carpeta | Origen | Versión | Licencia |
| --- | --- | --- | --- |
| `leaflet/` | https://unpkg.com/leaflet@1.9.4/dist/ | 1.9.4 | BSD 2-Clause (`leaflet/LICENSE`) |
| `dm-sans/` | https://unpkg.com/@fontsource-variable/dm-sans@5.3.1/files/ | 5.3.1 | SIL OFL 1.1 (`dm-sans/LICENSE`) |

Hashes sha256 de Leaflet (iguales a los que publica el proyecto Leaflet):

- `leaflet.css`: `p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=`
- `leaflet.js`: `20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=`

Para actualizar una biblioteca, reemplaza los archivos de su carpeta, actualiza esta tabla y corre las pruebas de interfaz (`core.test_e2e`).
