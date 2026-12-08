"""Acceso desde la red local (iniciar.ps1 -EnRed): solo se agregan IP privadas a ALLOWED_HOSTS."""
from django.test import SimpleTestCase

from config.red import hosts_de_red


class NetworkHostsTests(SimpleTestCase):
    def test_accepts_private_ipv4_from_home_wifi_and_hotspots(self):
        self.assertEqual(
            hosts_de_red(' 192.168.1.20, 10.0.0.5 ,172.20.10.2,192.168.137.1'),
            ['192.168.1.20', '10.0.0.5', '172.20.10.2', '192.168.137.1'],
        )

    def test_rejects_wildcards_names_and_public_or_special_addresses(self):
        valor = '*,.example.com,panorama.cl,8.8.8.8,127.0.0.1,169.254.3.4,fd00::1,192.168.1.300,'
        self.assertEqual(hosts_de_red(valor), [])

    def test_empty_or_missing_value_adds_nothing_and_duplicates_are_removed(self):
        self.assertEqual(hosts_de_red(None), [])
        self.assertEqual(hosts_de_red(''), [])
        self.assertEqual(hosts_de_red('192.168.1.20,192.168.1.20'), ['192.168.1.20'])
