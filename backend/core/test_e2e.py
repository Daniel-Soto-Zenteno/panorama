"""Pruebas de interfaz de punta a punta con un navegador real (Playwright + Chromium).

Levantan el servidor de pruebas de Django con una base temporal y los ejemplos de
`seed_design`, y recorren la aplicación como lo haría una persona: mapa y leyenda,
registro y publicación desde un punto del mapa, edición y borrado, moderación,
errores de inicio de sesión, vista móvil y las cuentas de la demostración.

Funcionan sin internet: Leaflet y la fuente se sirven desde frontend/vendor/ y la prueba bloquea
todo pedido fuera del servidor local; las teselas del mapa se reemplazan por una imagen vacía.
Así comprueban también que la página funciona sin conexión.

Requieren `requirements-e2e.txt` y un navegador (`python -m playwright install chromium`
o Google Chrome instalado). Sin Playwright se omiten; con PANORAMA_E2E=1 (como en la
integración continua) su ausencia es un error.

    python backend/manage.py test core.test_e2e --settings=config.settings_local
"""
import base64
import os
import re
import unittest
from io import StringIO

from django.contrib.auth import get_user_model
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.cache import cache
from django.core.management import call_command
from django.core.servers.basehttp import WSGIServer
from django.test import override_settings, tag
from django.test.testcases import LiveServerThread, QuietWSGIRequestHandler
from django.utils import timezone

from .models import Actividad

try:
    from playwright.sync_api import Error as PlaywrightError, expect, sync_playwright
except ImportError:  # Dependencia opcional: requirements-e2e.txt
    sync_playwright = None

REQUIRED = os.environ.get('PANORAMA_E2E') == '1'
PASSWORD = 'Lago-Llanquihue-2026'
BLANK_TILE = base64.b64decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII='
)


class SingleThreadLiveServer(LiveServerThread):
    """Atiende una solicitud a la vez.

    Con SQLite en memoria, todos los hilos del servidor de pruebas comparten una sola conexión,
    y la interfaz pide varias rutas en paralelo; con hilos, una transacción de una solicitud
    puede mezclarse con otra (sesiones perdidas de forma intermitente). El servidor real no
    comparte conexiones. Sin hilos, Django cierra cada conexión HTTP al responder.
    """

    def _create_server(self, connections_override=None):
        return WSGIServer((self.host, self.port), QuietWSGIRequestHandler, allow_reuse_address=False)


@tag('e2e')
@unittest.skipUnless(sync_playwright or REQUIRED, 'Playwright no está instalado (requirements-e2e.txt).')
class BrowserTests(StaticLiveServerTestCase):
    server_thread_class = SingleThreadLiveServer

    @classmethod
    def setUpClass(cls):
        if sync_playwright is None:
            raise RuntimeError('PANORAMA_E2E=1 exige Playwright: pip install -r requirements-e2e.txt')
        # Playwright síncrono mantiene un bucle asyncio en este hilo; las consultas del ORM
        # de la propia prueba son síncronas y seguras.
        cls._async_unsafe = os.environ.get('DJANGO_ALLOW_ASYNC_UNSAFE')
        os.environ['DJANGO_ALLOW_ASYNC_UNSAFE'] = 'true'
        super().setUpClass()
        cls.playwright = sync_playwright().start()
        try:
            cls.browser = cls.launch_browser()
        except Exception:
            cls.playwright.stop()
            super().tearDownClass()
            raise

    @classmethod
    def launch_browser(cls):
        errors = []
        for options in ({}, {'channel': 'chrome'}):  # Chromium de Playwright o Chrome instalado
            try:
                return cls.playwright.chromium.launch(**options)
            except PlaywrightError as e:
                errors.append(str(e).splitlines()[0])
        message = 'No hay navegador para las pruebas: python -m playwright install chromium. ' + ' | '.join(errors)
        if REQUIRED:
            raise RuntimeError(message)
        raise unittest.SkipTest(message)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()
        super().tearDownClass()
        if cls._async_unsafe is None:
            os.environ.pop('DJANGO_ALLOW_ASYNC_UNSAFE', None)
        else:
            os.environ['DJANGO_ALLOW_ASYNC_UNSAFE'] = cls._async_unsafe

    def setUp(self):
        cache.clear()  # Límite de intentos: cada prueba parte de cero.
        call_command('seed_design', stdout=StringIO())
        self.errors = []
        self.external = []
        self.contexts = []

    def tearDown(self):
        for context in self.contexts:
            context.close()
        self.assertEqual(self.errors, [], 'Errores de JavaScript en la página')
        self.assertEqual(self.external, [], 'La página pidió recursos de internet')

    def open(self, mobile=False, secure=True):
        options = dict(locale='es-CL', timezone_id='America/Santiago')
        if mobile:
            options.update(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True)
        else:
            options.update(viewport={'width': 1280, 'height': 800})
        context = self.browser.new_context(**options)
        self.contexts.append(context)
        context.route('**/*', self.offline)
        if not secure:
            # Como un celular que entra por la IP de la red local (http): sin contexto seguro.
            context.add_init_script("Object.defineProperty(window, 'isSecureContext', {get: () => false})")
        page = context.new_page()
        page.on('pageerror', lambda e: self.errors.append(str(e)))
        page.goto(self.live_server_url + '/')
        expect(page.locator('#map-legend .legend-item')).to_have_count(4)
        return page

    def offline(self, route):
        """Sin internet: solo responde el servidor de pruebas; las teselas del mapa, con una imagen vacía."""
        url = route.request.url
        if url.startswith(self.live_server_url):
            route.continue_()
        elif url.startswith('https://tile.openstreetmap.org/'):
            route.fulfill(status=200, content_type='image/png', body=BLANK_TILE)
        else:
            self.external.append(url)
            route.abort('internetdisconnected')

    def login(self, page, username, then_profile=True, password=PASSWORD):
        page.locator('#open-profile').click()
        page.locator('#auth-username').fill(username)
        page.locator('#auth-password').fill(password)
        page.locator('#auth-submit').click()
        if then_profile:
            expect(page.locator('#auth-error')).to_have_text('')
            expect(page.locator('#profile-dialog')).to_be_visible()

    def submit_post(self, page, method):
        """Envía el formulario y espera la respuesta del servidor (el aviso anterior puede seguir visible)."""
        with page.expect_response(lambda r: '/api/activities/' in r.url and r.request.method == method) as response:
            page.locator('#post-submit').click()
        self.assertIn(response.value.status, (200, 201), response.value.text())
        expect(page.locator('#post-dialog')).to_be_hidden()
        expect(page.locator('#toast')).to_have_text('Propuesta enviada al equipo moderador')

    def legend(self, page, name):
        return page.locator('#map-legend .legend-item', has_text=name)

    def test_map_legend_filters_and_shows_pins(self):
        page = self.open()
        expect(page.locator('#map .leaflet-marker-icon').first).to_be_visible()
        total = page.locator('#result-count').inner_text()
        self.assertRegex(total, r'^\d+ publicaciones$')

        sports = self.legend(page, 'Deportes')
        sports.click()
        expect(page.locator('#result-count')).to_have_text('3 publicaciones')
        expect(sports).to_have_attribute('aria-pressed', 'true')
        titles = page.locator('#feed-body .post .post-title').all_inner_texts()
        self.assertCountEqual(titles, ['Básquetbol en el barrio', 'Pedalea junto al lago', 'Corrida familiar 5K'])

        sports.click()
        expect(page.locator('#result-count')).to_have_text(total)
        expect(sports).to_have_attribute('aria-pressed', 'false')

    def test_user_registers_publishes_from_map_edits_and_deletes(self):
        page = self.open()
        # Clic derecho sobre el mapa, fuera del panel lateral: publicar en ese punto.
        page.mouse.click(1000, 600, button='right')
        page.get_by_role('button', name='Publicar en este punto').click()

        # Sin sesión se pide la cuenta; al crearla se abre el formulario con el punto elegido.
        expect(page.locator('#auth-dialog')).to_be_visible()
        page.locator('#auth-toggle').click()
        page.locator('#auth-username').fill('vecina_e2e')
        page.locator('#auth-password').fill(PASSWORD)
        page.locator('#auth-submit').click()
        expect(page.locator('#post-dialog')).to_be_visible()
        expect(page.locator('#post-lat')).not_to_have_value('')
        lat = float(page.locator('#post-lat').input_value())
        lng = float(page.locator('#post-lng').input_value())

        page.locator('#post-category').select_option('sport')
        page.locator('#post-title-input').fill('Trote en la costanera')
        page.locator('#post-description').fill('Salida grupal de prueba para la integración.')
        page.locator('#post-date').fill('2027-03-10T18:00')
        page.locator('#post-place').fill('Muelle')
        page.locator('#post-price-mode').select_option('paid')
        page.locator('#post-price').fill('3000')
        self.submit_post(page, 'POST')

        post = Actividad.objects.get(titulo='Trote en la costanera')
        self.assertEqual(post.creado_por.username, 'vecina_e2e')
        self.assertEqual(post.estado, 'pending')
        self.assertEqual(post.categoria, 'Deportes')
        self.assertEqual((post.precio, post.lugar), (3000, 'Muelle'))
        self.assertAlmostEqual(post.latitud, lat, places=4)
        self.assertAlmostEqual(post.longitud, lng, places=4)
        when = timezone.localtime(post.fecha_hora)
        self.assertEqual((when.year, when.month, when.day, when.hour), (2027, 3, 10, 18))

        # La autora ve su propuesta en revisión y la edita.
        page.locator('#feed-body .post-title', has_text='Trote en la costanera').click()
        expect(page.locator('#detail-body')).to_contain_text('En revisión')
        page.locator('#detail-body').get_by_role('button', name='Editar').click()
        expect(page.locator('#post-title-input')).to_have_value('Trote en la costanera')
        expect(page.locator('#post-price')).to_have_value('3000')
        page.locator('#post-title-input').fill('Trote al atardecer')
        page.locator('#post-price-mode').select_option('free')
        self.submit_post(page, 'PATCH')
        post.refresh_from_db()
        self.assertEqual((post.titulo, post.precio, post.estado), ('Trote al atardecer', 0, 'pending'))

        # Y la elimina, confirmando el aviso del navegador.
        page.locator('#feed-body .post-title', has_text='Trote al atardecer').click()
        page.once('dialog', lambda dialog: dialog.accept())
        page.locator('#detail-body').get_by_role('button', name='Eliminar').click()
        expect(page.locator('#toast')).to_have_text('Publicación eliminada')
        self.assertFalse(Actividad.objects.filter(pk=post.pk).exists())

    def test_moderator_approves_and_regular_user_cannot_review(self):
        users = get_user_model().objects
        author = users.create_user(username='autor_e2e', password=PASSWORD)
        users.create_user(username='moderadora_e2e', password=PASSWORD, is_staff=True)
        pending = Actividad.objects.create(
            titulo='Limpieza de playa', categoria='Aire libre', zona='puerto-montt', latitud=-41.47,
            longitud=-72.94, todo_el_ano=True, horario='Sábado 10:00', descripcion='Propuesta de prueba.',
            estado='pending', creado_por=author)

        # Una cuenta común no tiene acceso a la revisión.
        page = self.open()
        self.login(page, 'autor_e2e')
        expect(page.locator('#profile-content')).to_contain_text('Cerrar sesión')
        expect(page.get_by_role('button', name='Revisar contenido')).to_have_count(0)

        # La moderadora aprueba la propuesta desde su panel.
        page = self.open()
        expect(page.locator('#feed-body')).not_to_contain_text('Limpieza de playa')
        self.login(page, 'moderadora_e2e')
        page.get_by_role('button', name='Revisar contenido').click()
        card = page.locator('#moderation-content .community-card', has_text='Limpieza de playa')
        card.get_by_role('button', name='Publicar', exact=True).click()
        expect(page.locator('#toast')).to_have_text('Publicación aprobada')
        pending.refresh_from_db()
        self.assertEqual(pending.estado, 'published')
        self.assertFalse(pending.destacado)

        # Ya publicada, la ve cualquier visitante.
        visitor = self.open()
        expect(visitor.locator('#feed-body')).to_contain_text('Limpieza de playa')

    def test_login_errors_are_explained_and_throttled(self):
        get_user_model().objects.create_user(username='olvidadiza', password=PASSWORD)
        page = self.open()
        page.locator('#open-profile').click()
        page.locator('#auth-username').fill('olvidadiza')
        messages = []
        for _ in range(6):
            page.locator('#auth-password').fill('clave-equivocada')
            with page.expect_response(re.compile(r'/api/login/$')) as response:
                page.locator('#auth-submit').click()
            messages.append((response.value.status, page.locator('#auth-error').inner_text()))
        self.assertEqual(messages[0], (401, 'Usuario o contraseña incorrectos.'))
        self.assertEqual(messages[4][0], 401)
        self.assertEqual(messages[5][0], 429)
        self.assertRegex(messages[5][1], r'^Demasiados intentos\. Espera \d+ minutos?')
        # El diálogo sigue abierto y usable: no hay caída de la interfaz.
        expect(page.locator('#auth-dialog')).to_be_visible()
        expect(page.locator('#auth-submit')).to_be_enabled()

    def test_mobile_legend_controls_and_touch_hint(self):
        page = self.open(mobile=True)
        expect(page.locator('#toast')).to_contain_text('mantén presionado el mapa')

        legend = page.locator('#map-legend').bounding_box()
        feed = page.locator('#feed').bounding_box()
        fit = page.get_by_role('button', name='Ver toda la zona')
        expect(fit).to_be_visible()
        expect(fit.locator('.button-label')).to_be_hidden()
        fit_box = fit.bounding_box()
        self.assertLessEqual(legend['y'] + legend['height'], feed['y'], 'La leyenda queda bajo el panel')
        self.assertLessEqual(legend['x'] + legend['width'], fit_box['x'], 'La leyenda tapa los botones')
        self.assertLess(abs(legend['y'] - fit_box['y']), fit_box['height'], 'Leyenda y botones en la misma fila')

        self.legend(page, 'Deportes').tap()
        expect(page.locator('#result-count')).to_have_text('3 publicaciones')

        # El consejo aparece solo en la primera visita.
        page.reload()
        expect(page.locator('#map-legend .legend-item')).to_have_count(4)
        expect(page.locator('#toast')).to_be_hidden()

    def test_nearby_explains_it_needs_https_over_local_network(self):
        page = self.open(secure=False)
        page.locator('#map-locate').click()
        expect(page.locator('#toast')).to_contain_text('necesita una conexión segura (https)')
        expect(page.locator('#map-locate')).to_be_enabled()
        expect(page.locator('#radius-origin')).to_have_text('Centro de la ciudad')

    def test_demo_accounts_cover_the_presentation(self):
        from .management.commands.preparar_demo import DEMO_PASSWORD, PENDING_COMMUNITY, PENDING_POST
        with override_settings(DEBUG=True):
            call_command('preparar_demo', stdout=StringIO())
        page = self.open()
        expect(page.locator('#feed-body')).not_to_contain_text(PENDING_POST)
        self.login(page, 'moderadora', password=DEMO_PASSWORD)
        expect(page.locator('#profile-content')).to_contain_text('Equipo Panorama')
        page.get_by_role('button', name='Revisar contenido').click()
        review = page.locator('#moderation-content')
        expect(review).to_contain_text(PENDING_POST)
        page.locator('[data-review="communities"]').click()
        expect(review).to_contain_text(PENDING_COMMUNITY)
        page.locator('[data-review="reports"]').click()
        expect(review).to_contain_text('Información engañosa')
        expect(review).to_contain_text('Una tarde entre libros')

        # La cuenta común ve su guardado y la conversación de ejemplo.
        page = self.open()
        self.login(page, 'camila', password=DEMO_PASSWORD)
        expect(page.locator('#profile-content')).to_contain_text('1Guardados')
        page.keyboard.press('Escape')
        page.locator('#feed-body .post-title', has_text='Concierto al atardecer').click()
        expect(page.locator('#detail-body')).to_contain_text('¿Alguien sabe si conviene llevar silla?')
