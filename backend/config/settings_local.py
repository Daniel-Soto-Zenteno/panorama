"""Desarrollo local con SQLite, sin modificar la configuración PostgreSQL."""
import os
import secrets
from pathlib import Path

secret_path = Path(__file__).resolve().parent.parent / '.local-secret-key'
if 'SECRET_KEY' not in os.environ:
    try:
        with secret_path.open('x', encoding='utf-8') as secret_file:
            secret_file.write(secrets.token_urlsafe(48))
    except FileExistsError:
        pass
    os.environ['SECRET_KEY'] = secret_path.read_text(encoding='utf-8').strip()
for key in ('DB_NAME', 'DB_USER', 'DB_PASSWORD'):
    os.environ.setdefault(key, 'unused')

from .settings import *  # noqa: F403
from .red import hosts_de_red

DEBUG = True
# El entorno local corre sobre http: sin cookies seguras, redirección ni HSTS.
SECURE_COOKIES = SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = False
SECURE_SSL_REDIRECT = False
SECURE_HSTS_SECONDS = 0
DESIGN_PREVIEW = False
# PANORAMA_HOSTS lo fija iniciar.ps1 -EnRed solo mientras corre, para abrir la página desde un celular.
ALLOWED_HOSTS = ['localhost', '127.0.0.1', 'testserver', *hosts_de_red(os.environ.get('PANORAMA_HOSTS'))]
# PANORAMA_SQLITE elige otro archivo dentro de backend/ (iniciar.ps1 -Demo usa demo.sqlite3).
SQLITE_NAME = Path(os.environ.get('PANORAMA_SQLITE') or 'design.sqlite3').name
DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': BASE_DIR / SQLITE_NAME}}
