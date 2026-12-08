"""Límite de intentos para inicio de sesión y registro (protección contra fuerza bruta).

Usa la caché de Django. Con la caché por defecto (memoria local) el conteo es por proceso;
en un despliegue con varios procesos conviene una caché compartida (base de datos o Redis).
La IP se toma de REMOTE_ADDR: no se confía en X-Forwarded-For, que el cliente puede falsificar.
"""
import hashlib
import math
import time

from django.core.cache import cache

# (máximo de intentos, ventana en segundos)
LIMITS = {
    'login-user': (5, 15 * 60),   # fallos por IP + usuario
    'login-ip': (20, 15 * 60),    # fallos por IP, sin importar el usuario
    'register-ip': (10, 60 * 60), # intentos de registro por IP
}


def client_ip(request):
    return request.META.get('REMOTE_ADDR', '') or 'desconocida'


def _key(scope, ident):
    digest = hashlib.sha256(f'{scope}:{ident}'.encode()).hexdigest()
    return f'panorama:throttle:{digest}'


def retry_after(scope, ident):
    """Segundos de espera si el límite está agotado; 0 si se puede intentar."""
    limit, _ = LIMITS[scope]
    count, until = cache.get(_key(scope, ident), (0, 0))
    remaining = until - time.time()
    return math.ceil(remaining) if count >= limit and remaining > 0 else 0


def hit(scope, ident):
    """Registra un intento dentro de la ventana vigente (o abre una nueva)."""
    _, window = LIMITS[scope]
    key, now = _key(scope, ident), time.time()
    count, until = cache.get(key, (0, 0))
    if until <= now:
        count, until = 0, now + window
    cache.set(key, (count + 1, until), timeout=math.ceil(until - now))


def reset(scope, ident):
    cache.delete(_key(scope, ident))
