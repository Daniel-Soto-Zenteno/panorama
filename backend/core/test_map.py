"""Contrato del precio de las publicaciones (badges «Gratis» y «Precio por confirmar» del mapa)."""
import json
from io import StringIO
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from .models import Actividad


class PriceContractTests(TestCase):
    def setUp(self):
        self.mod = get_user_model().objects.create_user(username='moderador', is_staff=True)
        self.user = get_user_model().objects.create_user(username='vecina')
        self.payload = dict(title='Concierto en la plaza', category='Cultura', zone='puerto-varas',
                            lat=-41.32, lng=-72.98, all_year=False, date='2027-01-10T19:00:00-03:00',
                            place='Plaza de Armas')

    def send(self, method, url, data):
        return getattr(self.client, method)(url, data=json.dumps(data), content_type='application/json')

    def test_price_defaults_to_unconfirmed(self):
        self.client.force_login(self.mod)
        r = self.send('post', '/api/activities/', self.payload)
        self.assertEqual(r.status_code, 201)
        self.assertIsNone(r.json()['activity']['price'])
        self.assertEqual(r.json()['activity']['place'], 'Plaza de Armas')

    def test_free_and_paid_prices_round_trip(self):
        self.client.force_login(self.mod)
        free = self.send('post', '/api/activities/', dict(self.payload, price=0)).json()['activity']
        self.assertEqual(free['price'], 0)
        paid = self.send('patch', f"/api/activities/{free['id']}/", {'price': 3500}).json()['activity']
        self.assertEqual(paid['price'], 3500)
        self.assertEqual(Actividad.objects.get(pk=free['id']).precio, 3500)
        cleared = self.send('patch', f"/api/activities/{free['id']}/", {'price': None}).json()['activity']
        self.assertIsNone(cleared['price'])
        listed = self.client.get('/api/activities/').json()['activities']
        self.assertIn('price', listed[0])

    def test_invalid_prices_are_rejected(self):
        self.client.force_login(self.mod)
        for bad in (-1, 1.5, '3000', True, 10_000_001, [1]):
            with self.subTest(price=bad):
                r = self.send('post', '/api/activities/', dict(self.payload, price=bad))
                self.assertEqual(r.status_code, 400)
        self.assertFalse(Actividad.objects.exists())

    def test_regular_user_can_set_price_but_stays_pending(self):
        self.client.force_login(self.user)
        r = self.send('post', '/api/activities/', dict(self.payload, price=0, featured=True))
        self.assertEqual(r.status_code, 201)
        activity = r.json()['activity']
        self.assertEqual((activity['price'], activity['status'], activity['featured']), (0, 'pending', False))

    def test_seed_creates_dated_examples_with_prices(self):
        call_command('seed_design', stdout=StringIO())
        call_command('seed_design', stdout=StringIO())  # idempotente
        dated = Actividad.objects.filter(es_ejemplo=True, todo_el_ano=False)
        self.assertEqual(dated.count(), 3)
        self.assertTrue(all(a.fecha_hora for a in dated))
        self.assertTrue(Actividad.objects.filter(es_ejemplo=True, precio=0).exists())
