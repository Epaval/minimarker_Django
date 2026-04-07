# usuarios/backends.py
from django.contrib.auth.backends import BaseBackend
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.utils import timezone
import logging

logger = logging.getLogger('usuarios.auth')

Empleado = get_user_model()

class FichaAuthBackend(BaseBackend):
    """
    Backend personalizado que permite autenticación con:
    - ficha (código interno del empleado)
    - username (campo por defecto de Django)
    - email (opcional)
    
    Además valida que el empleado esté activo.
    """
    
    def authenticate(self, request, username=None, password=None, **kwargs):
        """
        Autentica un empleado usando ficha, username o email + password.
        
        Args:
            username: Puede ser ficha, username o email
            password: Contraseña en texto plano
        """
        if username is None or password is None:
            return None
        
        # Limpiar entrada
        username = str(username).strip()
        
        try:
            # Buscar empleado por ficha, username o email
            empleado = Empleado.objects.get(
                Q(ficha__iexact=username) |
                Q(username__iexact=username) |
                Q(email__iexact=username)
            )
        except Empleado.DoesNotExist:
            # Registrar intento fallido (para auditoría y seguridad)
            logger.warning(f"Intento de login fallido - Usuario no encontrado: {username}")
            self._registrar_intento_fallido(username, request)
            return None
        
        # Validar que la contraseña sea correcta
        if not empleado.check_password(password):
            logger.warning(f"Intento de login fallido - Contraseña incorrecta: {empleado.ficha}")
            self._registrar_intento_fallido(username, request, empleado)
            return None
        
        # Validar que el empleado esté activo
        if not empleado.activo:
            logger.warning(f"Intento de login bloqueado - Empleado inactivo: {empleado.ficha}")
            return None
        
        # Validar que tenga permiso de staff si accede al admin (opcional)
        # if request and request.path.startswith('/admin/') and not empleado.is_staff:
        #     return None
        
        # ✅ Autenticación exitosa
        logger.info(f"Login exitoso - Empleado: {empleado.ficha} - IP: {self._get_ip(request)}")
        
        # Actualizar último login
        empleado.last_login = timezone.now()
        empleado.save(update_fields=['last_login'])
        
        return empleado
    
    def get_user(self, user_id):
        """Obtiene un usuario por su ID para sesiones persistentes"""
        try:
            return Empleado.objects.get(pk=user_id, activo=True)
        except Empleado.DoesNotExist:
            return None
    
    def _get_ip(self, request):
        """Obtiene la IP del cliente considerando proxies"""
        if not request:
            return 'unknown'
        
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', 'unknown')
    
    def _registrar_intento_fallido(self, identifier, request, empleado=None):
        """
        Registra intentos fallidos para detectar ataques de fuerza bruta.
        (Implementación básica - se puede expandir con Redis para rate limiting)
        """
        from django.core.cache import cache
        
        ip = self._get_ip(request)
        key = f"login_failed:{ip}:{identifier}"
        
        # Incrementar contador en cache (expira en 1 hora)
        current = cache.get(key, 0)
        cache.set(key, current + 1, 3600)
        
        # Si hay más de 5 intentos en 1 hora, bloquear temporalmente
        if current >= 5:
            logger.error(f"🚨 POSIBLE ATAQUE: Múltiples intentos fallidos desde {ip} para {identifier}")
            # Aquí podrías bloquear la IP o enviar alerta al admin