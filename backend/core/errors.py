"""Errores de la API siempre en JSON ({"error": ...}), incluso los que genera Django.

Sin esto, un 404 de ruta, un 405 de método o un fallo de CSRF bajo /api/ llegan como HTML
y la interfaz solo puede mostrar un mensaje genérico.
"""
from django.conf import settings
from django.http import JsonResponse
from django.views.csrf import csrf_failure as default_csrf_failure

API_PREFIX = '/api/'
MESSAGES = {
    400: 'Solicitud inválida.',
    401: 'Inicia sesión.',
    403: 'No tienes permiso para esta operación.',
    404: 'Recurso no encontrado.',
    405: 'Método no permitido en esta ruta.',
    413: 'La solicitud es demasiado grande.',
    429: 'Demasiados intentos. Espera un momento y vuelve a intentarlo.',
}
SERVER_ERROR = 'Ocurrió un error en el servidor. Vuelve a intentarlo.'
CSRF_ERROR = 'Tu sesión de seguridad expiró. Vuelve a intentarlo.'
KEPT_HEADERS = ('Allow', 'Retry-After')


def is_api(request):
    return request.path.startswith(API_PREFIX)


class ApiJsonErrorsMiddleware:
    """Convierte en JSON las respuestas de error no JSON de las rutas /api/."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        status = response.status_code
        if not is_api(request) or status < 400:
            return response
        if response.get('Content-Type', '').startswith('application/json'):
            return response
        # En desarrollo se conserva la página de depuración de los errores 500.
        if status >= 500 and settings.DEBUG:
            return response
        text = MESSAGES.get(status, SERVER_ERROR if status >= 500 else 'No se pudo completar la operación.')
        converted = JsonResponse({'error': text}, status=status)
        for header in KEPT_HEADERS:
            if header in response:
                converted[header] = response[header]
        return converted


def csrf_failure(request, reason=''):
    """Fallo de CSRF: en la API responde JSON con code="csrf" para que el cliente renueve el token."""
    if is_api(request):
        return JsonResponse({'error': CSRF_ERROR, 'code': 'csrf'}, status=403)
    return default_csrf_failure(request, reason=reason)
