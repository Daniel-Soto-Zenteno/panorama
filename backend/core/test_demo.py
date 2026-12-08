"""Comando preparar_demo: cuentas y casos de la demostración, repetibles antes de cada ensayo."""
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from .management.commands.preparar_demo import DEMO_PASSWORD, PENDING_COMMUNITY, PENDING_POST
from .models import Actividad, Comunidad, Conversacion, Guardado, Reporte


def prepare():
    out = StringIO()
    call_command('preparar_demo', stdout=out)
    return out.getvalue()


@override_settings(DEBUG=True)
class DemoCommandTests(TestCase):
    def test_refuses_outside_local_environment(self):
        with override_settings(DEBUG=False), self.assertRaisesMessage(CommandError, 'DEBUG=True'):
            prepare()
        self.assertFalse(get_user_model().objects.exists())

    def test_accounts_have_expected_roles_and_can_log_in(self):
        output = prepare()
        self.assertIn(DEMO_PASSWORD, output)
        users = get_user_model().objects
        self.assertTrue(users.get(username='moderadora').is_staff)
        self.assertFalse(users.get(username='camila').is_staff)
        self.assertFalse(users.filter(is_superuser=True).exists())
        for username, is_admin in (('moderadora', True), ('camila', False)):
            r = self.client.post('/api/login/', {'username': username, 'password': DEMO_PASSWORD},
                                 content_type='application/json')
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.json()['is_admin'], is_admin)
            self.client.post('/api/logout/')

    def test_creates_cases_to_show_moderation(self):
        prepare()
        tomas = get_user_model().objects.get(username='tomas')
        post = Actividad.objects.get(titulo=PENDING_POST)
        self.assertEqual((post.estado, post.creado_por, post.es_ejemplo), ('pending', tomas, True))
        self.assertFalse(Comunidad.objects.get(nombre=PENDING_COMMUNITY).aprobado)
        self.assertEqual(Reporte.objects.filter(resuelto=False).count(), 1)
        self.assertEqual(Conversacion.objects.filter(actividad__titulo='Concierto al atardecer').count(), 2)
        self.assertTrue(Guardado.objects.filter(usuario__username='camila').exists())
        # Los ejemplos de diseño también quedan cargados.
        self.assertEqual(Actividad.objects.filter(es_ejemplo=True, creado_por__isnull=True).count(), 10)

    def test_running_again_resets_a_used_rehearsal(self):
        prepare()
        Actividad.objects.filter(titulo=PENDING_POST).update(estado='published', destacado=True)
        Comunidad.objects.filter(nombre=PENDING_COMMUNITY).update(aprobado=True)
        Reporte.objects.update(resuelto=True)
        Conversacion.objects.all().delete()
        get_user_model().objects.filter(username='camila').update(is_staff=True)

        prepare()
        post = Actividad.objects.get(titulo=PENDING_POST)
        self.assertEqual((post.estado, post.destacado), ('pending', False))
        self.assertFalse(Comunidad.objects.get(nombre=PENDING_COMMUNITY).aprobado)
        self.assertEqual(Reporte.objects.filter(resuelto=False).count(), 1)
        self.assertEqual(Conversacion.objects.count(), 2)
        self.assertFalse(get_user_model().objects.get(username='camila').is_staff)
        self.assertEqual(get_user_model().objects.count(), 3)
        self.assertEqual(Actividad.objects.filter(titulo=PENDING_POST).count(), 1)
