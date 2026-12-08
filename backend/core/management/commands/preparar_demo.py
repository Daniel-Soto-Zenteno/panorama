"""Prepara la demostración: ejemplos de diseño, cuentas ficticias y casos para mostrar la moderación.

Solo corre con DEBUG=True (entorno local). Cada vez que se ejecuta devuelve los casos a su estado
inicial, aunque en un ensayo se hayan aprobado, resuelto o borrado. `iniciar.ps1 -Demo` lo usa sobre
una base aparte (demo.sqlite3), creada desde cero, que no toca design.sqlite3.
"""
from datetime import timedelta
from io import StringIO

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from core.models import Actividad, Comunidad, Conversacion, Guardado, Perfil, Reporte

DEMO_PASSWORD = 'Panorama-2026'
# usuario: (nombre visible, biografía, es moderador)
ACCOUNTS = {
    'moderadora': ('Equipo Panorama', 'Cuenta moderadora de demostración.', True),
    'camila': ('Camila', 'Me gusta salir a caminar por la costanera.', False),
    'tomas': ('Tomás', 'Organizo actividades en mi barrio.', False),
}
PENDING_POST = 'Taller de huerto urbano'
PENDING_COMMUNITY = 'Fotografía'


class Command(BaseCommand):
    help = 'Prepara datos y cuentas ficticias para la demostración (solo entorno local, DEBUG=True).'

    def add_arguments(self, parser):
        parser.add_argument('--password', default=DEMO_PASSWORD,
                            help=f'Contraseña de las cuentas de demostración (por defecto {DEMO_PASSWORD}).')

    def handle(self, *args, password, **options):
        if not settings.DEBUG:
            raise CommandError('preparar_demo crea cuentas con una contraseña conocida: '
                               'solo se permite en el entorno local (DEBUG=True).')
        call_command('seed_design', stdout=StringIO())
        users = {name: self.account(name, password, *data) for name, data in ACCOUNTS.items()}
        camila, tomas = users['camila'], users['tomas']

        # Propuesta pendiente de una cuenta común: la moderadora la aprueba en vivo.
        when = (timezone.localtime() + timedelta(days=6)).replace(hour=11, minute=0, second=0, microsecond=0)
        Actividad.objects.update_or_create(titulo=PENDING_POST, creado_por=tomas, defaults=dict(
            categoria=Actividad.Categoria.FERIAS, zona=Actividad.Zona.PUERTO_MONTT, latitud=-41.4705,
            longitud=-72.9265, lugar='Sede vecinal del barrio', precio=0, todo_el_ano=False, fecha_hora=when,
            descripcion='Aprendamos a armar almácigos con materiales reciclados. Propuesta ficticia de demostración.',
            ritmo='calm', tipo='event', estado='pending', destacado=False, comunidad=None, es_ejemplo=True))

        # Comunidad propuesta, pendiente de aprobación.
        Comunidad.objects.update_or_create(nombre=PENDING_COMMUNITY, defaults=dict(
            categoria=Actividad.Categoria.CULTURA, creado_por=tomas, aprobado=False, rechazada=False,
            descripcion='Salidas para fotografiar la ciudad y compartir lo aprendido. Comunidad ficticia de demostración.'))

        # Conversación, guardado y un reporte abierto sobre ejemplos existentes.
        concert = Actividad.objects.get(titulo='Concierto al atardecer', es_ejemplo=True, creado_por__isnull=True)
        for author, text in ((camila, '¿Alguien sabe si conviene llevar silla?'),
                             (tomas, 'Yo llevaré una manta; cerca de la costanera hay pasto.')):
            Conversacion.objects.get_or_create(actividad=concert, autor=author, texto=text)
        walk = Actividad.objects.get(titulo='Paseo por la costanera', es_ejemplo=True, creado_por__isnull=True)
        Guardado.objects.get_or_create(usuario=camila, actividad=walk)
        books = Actividad.objects.get(titulo='Una tarde entre libros', es_ejemplo=True, creado_por__isnull=True)
        Reporte.objects.update_or_create(actividad=books, autor=camila, defaults=dict(
            motivo='Información engañosa', resuelto=False,
            detalle='El horario de la publicación no coincide con lo que dice la descripción.'))

        self.stdout.write(self.style.SUCCESS('Demostración preparada. Todos los datos son ficticios.'))
        self.stdout.write('Cuentas (contraseña %s):' % password)
        for name, (display, _, moderator) in ACCOUNTS.items():
            self.stdout.write(f'  {name:<11} {display} ({"moderadora" if moderator else "cuenta común"})')
        self.stdout.write(f'Pendientes para revisar: «{PENDING_POST}», comunidad «{PENDING_COMMUNITY}» y un reporte.')

    def account(self, username, password, display, bio, moderator):
        user, _ = get_user_model().objects.get_or_create(username=username)
        user.set_password(password)
        user.is_staff = moderator
        user.is_superuser = False
        user.is_active = True
        user.save()
        Perfil.objects.update_or_create(usuario=user, defaults=dict(nombre=display, biografia=bio))
        return user
