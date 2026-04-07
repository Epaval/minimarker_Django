# usuarios/decorators.py
from functools import wraps
from django.contrib.auth.decorators import user_passes_test, login_required
from django.contrib.auth import logout
from django.utils.http import url_has_allowed_host_and_scheme
from django.shortcuts import redirect
from django.contrib import messages
from django.http import JsonResponse

 

def ajax_login_required(view_func):
    """
    Decorador para vistas AJAX: retorna JSON 401 en lugar de redirigir.
    """
    from functools import wraps
    
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({'success': False, 'error': 'No autenticado'}, status=401)
        return view_func(request, *args, **kwargs)
    
    return _wrapped_view


def ajax_cajero_required(view_func):
    """
    Decorador para vistas AJAX de cajero: retorna JSON 403 si no tiene permisos.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({
                'success': False,
                'error': 'No autenticado'
            }, status=401)
        
        # Verificar si es cajero o admin
        if not (hasattr(request.user, 'es_cajero') and 
                (request.user.es_cajero() or request.user.es_administrador())):
            return JsonResponse({
                'success': False,
                'error': 'Permisos insuficientes. Se requiere rol de cajero.'
            }, status=403)
        
        return view_func(request, *args, **kwargs)
    return _wrapped_view

# =============================================================================
# 🎯 DECORADORES DE ROLES
# =============================================================================

def role_required(*roles):
    """
    Decorador para restringir vistas a empleados con roles específicos.
    
    Uso:
    @role_required('Cajero', 'Administracion')
    def mi_vista(request):
        ...
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            user = request.user
            
            if not user.is_authenticated:
                return redirect('login')
            
            # Verificar si tiene alguno de los roles permitidos
            user_groups = set(user.groups.values_list('name', flat=True))
            allowed_roles = set(roles)
            
            if user.is_superuser or user_groups & allowed_roles:
                return view_func(request, *args, **kwargs)
            
            # Acceso denegado
            messages.error(request, "No tienes permisos para acceder a esta sección.")
            return redirect('dashboard')
        
        return _wrapped_view
    return decorator


def cajero_required(view_func):
    """Decorador específico para cajeros"""
    return role_required('Cajero', 'Administracion')(view_func)


def inventario_required(view_func):
    """Decorador específico para gestión de inventario"""
    return role_required('Inventario', 'Administracion', 'GerenteArea')(view_func)


def gerente_required(view_func):
    """Decorador específico para gerentes"""
    return role_required('GerenteArea', 'Administracion')(view_func)


def admin_required(view_func):
    """Decorador específico para administradores"""
    return user_passes_test(
        lambda u: u.is_authenticated and (u.is_superuser or u.es_administrador()),
        login_url='dashboard',
        redirect_field_name=None
    )(view_func)


# =============================================================================
# 🔐 DECORADORES DE SEGURIDAD ADICIONALES
# =============================================================================

def caja_abierta_required(view_func):
    """
    Verifica que el cajero tenga una sesión de caja abierta.
    Usar solo en vistas de facturación.
    """
    @wraps(view_func)
    @cajero_required
    def _wrapped_view(request, *args, **kwargs):
        from ventas.models import SesionCaja
        
        sesion_activa = SesionCaja.objects.filter(
            cajero=request.user,
            fecha_cierre__isnull=True
        ).first()
        
        if not sesion_activa:
            messages.warning(request, "Debes abrir una caja antes de facturar.")
            return redirect('ventas:abrir_caja')
        
        # Agregar sesión al contexto de la request
        request.sesion_caja = sesion_activa
        return view_func(request, *args, **kwargs)
    
    return _wrapped_view


def empleado_activo_required(view_func):
    """Verifica que el empleado esté activo en cada request"""
    @wraps(view_func)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.activo:
            logout(request)
            messages.error(request, "Su cuenta ha sido desactivada. Contacte al administrador.")
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return _wrapped_view