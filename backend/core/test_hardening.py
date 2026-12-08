"""Errores de la API en JSON, renovación de CSRF y límite de intentos de acceso."""
import json
import time
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.http import HttpResponseServerError
from django.test import Client, RequestFactory, TestCase, override_settings

from . import throttle
from .errors import ApiJsonErrorsMiddleware


class ApiJsonErrorTests(TestCase):
    def test_unknown_api_route_returns_json_404(self):
        r = self.client.get('/api/no-existe/')
        self.assertEqual(r.status_code, 404)
        self.assertEqual(r['Content-Type'], 'application/json')
        self.assertIn('error', r.json())

    def test_wrong_method_returns_json_405_with_allow(self):
        r = self.client.get('/api/login/')
        self.assertEqual(r.status_code, 405)
        self.assertEqual(r.json()['error'], 'Método no permitido en esta ruta.')
        self.assertIn('POST', r['Allow'])

    def test_non_api_routes_keep_html(self):
        r = self.client.get('/no-existe/')
        self.assertEqual(r.status_code, 404)
        self.assertFalse(r['Content-Type'].startswith('application/json'))

    def test_csrf_failure_returns_json_with_code(self):
        client = Client(enforce_csrf_checks=True)
        r = client.post('/api/login/', data='{}', content_type='application/json')
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()['code'], 'csrf')
        token = client.get('/api/csrf/').json()['csrfToken']
        retry = client.post('/api/login/', data=json.dumps({'username': 'x', 'password': 'y'}),
                            content_type='application/json', HTTP_X_CSRFTOKEN=token)
        self.assertEqual(retry.status_code, 401)

    def test_server_errors_become_json_only_outside_debug(self):
        request = RequestFactory().get('/api/activities/')
        middleware = ApiJsonErrorsMiddleware(lambda r: HttpResponseServerError('<h1>boom</h1>'))
        with override_settings(DEBUG=False):
            r = middleware(request)
            self.assertEqual(r.status_code, 500)
            self.assertEqual(json.loads(r.content)['error'], 'Ocurrió un error en el servidor. Vuelve a intentarlo.')
        with override_settings(DEBUG=True):
            self.assertEqual(middleware(request).content, b'<h1>boom</h1>')

    def test_existing_json_errors_are_untouched(self):
        r = self.client.post('/api/activities/', data='{}', content_type='application/json')
        self.assertEqual((r.status_code, r.json()['error']), (401, 'Inicia sesión para publicar.'))


class LoginThrottleTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = get_user_model().objects.create_user(username='vecina', password='clave-de-prueba-9')

    def login(self, username='vecina', password='incorrecta', ip='10.0.0.1'):
        return self.client.post('/api/login/', data=json.dumps({'username': username, 'password': password}),
                                content_type='application/json', REMOTE_ADDR=ip)

    def test_blocks_after_five_failures_even_with_right_password(self):
        for _ in range(5):
            self.assertEqual(self.login().status_code, 401)
        blocked = self.login(password='clave-de-prueba-9')
        self.assertEqual(blocked.status_code, 429)
        self.assertGreater(int(blocked['Retry-After']), 0)
        self.assertIn('Demasiados intentos', blocked.json()['error'])
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_limit_is_per_ip_and_user(self):
        for _ in range(5):
            self.login()
        self.assertEqual(self.login(ip='10.0.0.2', password='clave-de-prueba-9').status_code, 200)

    def test_success_resets_user_counter(self):
        for _ in range(4):
            self.login()
        self.assertEqual(self.login(password='clave-de-prueba-9').status_code, 200)
        self.client.logout()
        for _ in range(4):
            self.assertEqual(self.login().status_code, 401)

    def test_ip_limit_across_usernames(self):
        for i in range(20):
            self.assertEqual(self.login(username=f'persona{i}').status_code, 401)
        self.assertEqual(self.login(password='clave-de-prueba-9').status_code, 429)

    def test_block_expires_after_window(self):
        for _ in range(5):
            self.login()
        self.assertEqual(self.login().status_code, 429)
        later = time.time() + throttle.LIMITS['login-user'][1] + 1
        with mock.patch('core.throttle.time.time', return_value=later):
            self.assertEqual(self.login(password='clave-de-prueba-9').status_code, 200)

    def test_register_limit_per_ip(self):
        for i in range(10):
            r = self.client.post('/api/register/', data=json.dumps({'username': f'nueva{i}', 'password': 'Panorama-Segura-2026'}),
                                 content_type='application/json', REMOTE_ADDR='10.0.0.9')
            self.assertEqual(r.status_code, 200)
            self.client.logout()
        r = self.client.post('/api/register/', data=json.dumps({'username': 'otra', 'password': 'Panorama-Segura-2026'}),
                             content_type='application/json', REMOTE_ADDR='10.0.0.9')
        self.assertEqual(r.status_code, 429)
        self.assertFalse(get_user_model().objects.filter(username='otra').exists())


class SecuritySettingsTests(TestCase):
    def test_local_settings_do_not_force_https_cookies(self):
        from config import settings_local
        self.assertFalse(settings_local.SESSION_COOKIE_SECURE)
        self.assertFalse(settings_local.CSRF_COOKIE_SECURE)
        self.assertFalse(settings_local.SECURE_SSL_REDIRECT)

    def test_csrf_failure_view_is_configured(self):
        self.assertEqual(settings.CSRF_FAILURE_VIEW, 'core.errors.csrf_failure')
