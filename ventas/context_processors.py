# ventas/context_processors.py
from django.utils import timezone
from .models import SesionCaja, Caja

def datos_caja(request):
    """
    Provee información de la sesión de caja actual a todos los templates.
    Disponible solo si el usuario está autenticado y es cajero.
    """
    if not request.user.is_authenticated:
        return {}
    
    # Verificar si el usuario puede facturar
    if not (request.user.es_cajero() or request.user.es_administrador()):
        return {}
    
    # Buscar sesión de caja activa para este usuario
    sesion_activa = SesionCaja.objects.filter(
        cajero=request.user,
        fecha_cierre__isnull=True
    ).select_related('caja').first()
    
    return {
        'sesion_caja_activa': sesion_activa,
        'puede_facturar': sesion_activa is not None,
        'caja_actual': sesion_activa.caja if sesion_activa else None,
    }