from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from core.models import Actividad, Comunidad


class Command(BaseCommand):
    help = 'Carga ejemplos ficticios para revisar el diseño local, sin crear cuentas.'

    def handle(self, *args, **options):
        rows = [
            ('Paseo por la costanera', 'Aire libre', 'puerto-varas', -41.318, -72.98, 'Un recorrido junto al lago para disfrutar el paisaje. Actividad ficticia de demostración.', 'Horario de ejemplo · 09:00 a 19:00', True),
            ('Básquetbol en el barrio', 'Deportes', 'puerto-montt', -41.472, -72.936, 'Una propuesta de actividad física al aire libre. Ejemplo ficticio para revisar el diseño.', 'Horario de ejemplo · Sábados 11:00', False),
            ('Encuentro de arte y oficios', 'Cultura', 'puerto-varas', -41.319, -72.984, 'Un espacio para conocer distintas expresiones creativas. Actividad ficticia de demostración.', 'Horario de ejemplo · 10:00 a 17:00', True),
            ('Feria de productores locales', 'Ferias y Comunidad', 'puerto-montt', -41.48, -72.96, 'Una propuesta de encuentro de la comunidad. Este ejemplo no anuncia una feria real.', 'Horario de ejemplo · Domingos 10:00', False),
            ('Una tarde entre libros', 'Cultura', 'puerto-montt', -41.466, -72.93, 'Una propuesta tranquila para compartir lecturas. Actividad ficticia de demostración.', 'Horario de ejemplo · Viernes 16:00', False),
            ('Pedalea junto al lago', 'Deportes', 'puerto-varas', -41.325, -72.97, 'Un recorrido de ejemplo para explorar el borde del lago. No corresponde a una convocatoria real.', 'Horario de ejemplo · 09:30 a 12:00', False),
            ('Explora los senderos', 'Aire libre', 'puerto-montt', -41.454, -72.91, 'Una propuesta para caminar y conocer el entorno. Ejemplo ficticio de diseño.', 'Horario de ejemplo · 09:00 a 18:00', False),
        ]
        for title, category, zone, lat, lng, description, schedule, featured in rows:
            Actividad.objects.get_or_create(titulo=title, defaults=dict(categoria=category,zona=zone,latitud=lat,longitud=lng,descripcion=description,horario=schedule,todo_el_ano=True,destacado=featured,es_ejemplo=True))
        Actividad.objects.filter(titulo__in=[r[0] for r in rows], creado_por__isnull=True).update(es_ejemplo=True)
        # Precios de ejemplo: 0 = gratis; sin valor = por confirmar.
        prices = {'Paseo por la costanera': 0, 'Básquetbol en el barrio': 0, 'Encuentro de arte y oficios': 2000, 'Feria de productores locales': 0, 'Explora los senderos': 0}
        for title, price in prices.items():
            Actividad.objects.filter(titulo=title, es_ejemplo=True, precio__isnull=True).update(precio=price)
        # Eventos con fecha relativa a hoy para revisar «Hoy», «Mañana» y «Faltan N días».
        now = timezone.localtime().replace(minute=0, second=0, microsecond=0)
        dated = [
            ('Concierto al atardecer', 'Cultura', 'puerto-varas', -41.3165, -72.9855, 'Costanera de Puerto Varas', 0, 19, True, 'Música en vivo junto al lago. Evento ficticio de demostración.'),
            ('Corrida familiar 5K', 'Deportes', 'puerto-montt', -41.4745, -72.9445, 'Costanera de Puerto Montt', 1, 10, False, 'Recorrido corto para todas las edades. Ejemplo ficticio, no es una convocatoria real.'),
            ('Taller de cerámica', 'Cultura', 'puerto-montt', -41.4693, -72.9402, 'Centro de Puerto Montt', 4, 16, False, 'Una tarde para aprender lo básico del modelado. Actividad ficticia de demostración.'),
        ]
        for title, category, zone, lat, lng, place, days, hour, featured, description in dated:
            when = (now + timedelta(days=days)).replace(hour=hour)
            Actividad.objects.update_or_create(titulo=title, creado_por__isnull=True, es_ejemplo=True, defaults=dict(
                categoria=category, zona=zone, latitud=lat, longitud=lng, lugar=place, descripcion=description,
                todo_el_ano=False, fecha_hora=when, destacado=featured,
                precio=None if title == 'Taller de cerámica' else (0 if days < 2 else 5000)))
        groups = [
            ('Deportes', 'Deportes', 'Encuentra con quién practicar, comparte encuentros deportivos y conversa sobre actividades en Puerto Montt y Puerto Varas.'),
            ('Arte y cultura', 'Cultura', 'Lectura, arte, talleres y encuentros para compartir lo que nos gusta.'),
            ('Aire libre', 'Aire libre', 'Caminatas, paseos y lugares para disfrutar el entorno de nuestras ciudades.'),
            ('Ferias y barrio', 'Ferias y Comunidad', 'Ferias, iniciativas locales y actividades para encontrarnos como comunidad.'),
        ]
        for name, category, description in groups:
            group, _ = Comunidad.objects.get_or_create(nombre=name, defaults=dict(categoria=category, descripcion=description, aprobado=True))
            # Solo los ejemplos identificados: no mover publicaciones reales ni independientes del usuario.
            titles = {'Deportes': ['Básquetbol en el barrio', 'Pedalea junto al lago'], 'Cultura': ['Una tarde entre libros'], 'Aire libre': ['Explora los senderos'], 'Ferias y Comunidad': ['Feria de productores locales']}[category]
            Actividad.objects.filter(titulo__in=titles, creado_por__isnull=True, comunidad__isnull=True).update(comunidad=group)
        self.stdout.write(self.style.SUCCESS('Ejemplos y comunidades de diseño preparados. No son eventos reales.'))
