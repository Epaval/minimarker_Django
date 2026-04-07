# usuarios/views.py
from django.shortcuts import render, redirect, resolve_url
from django.contrib.auth import login, logout, authenticate, get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils import timezone
from django.views.decorators.http import require_http_methods
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.cache import never_cache
from django.conf import settings
from .forms import EmpleadoAuthenticationForm
from auditoria.models import LogSesion  # Ajustar import según tu estructura

Empleado = get_user_model()

# =============================================================================
# 🎯 VISTA DE LOGIN
# =============================================================================

@sensitive_post_parameters()
@never_cache
def login_view(request):
    """
    Vista de login personalizada con ficha + password.
    """
    # Si ya está autenticado, redirigir al dashboard
    if request.user.is_authenticated:
        return redirect('usuarios:dashboard')
    
    next_page = request.GET.get('next', '')
    
    if request.method == 'POST':
        form = EmpleadoAuthenticationForm(request, data=request.POST)
        
        if form.is_valid():
            user = form.get_user()
            
            # ✅ Login exitoso
            login(request, user)
            
            # Configurar duración de sesión según preferencia
            if not form.cleaned_data.get('remember'):
                request.session.set_expiry(0)  # Sesión de navegador
            else:
                request.session.set_expiry(settings.SESSION_COOKIE_AGE)  # 8 horas por defecto
            
            # 📝 Registrar inicio de sesión en auditoría
            _registrar_log_sesion(request, user, 'INICIO')
            
            # Mensaje de bienvenida
            messages.success(request, f"¡Bienvenido, {user.nombre_corto}!")
            
            # Redirigir a página siguiente o dashboard
            return redirect(next_page if url_has_allowed_host_and_scheme(next_page, allowed_hosts={request.get_host()}) else 'usuarios:dashboard')
        else:
            # ❌ Login fallido
            messages.error(request, "Ficha/Usuario o contraseña incorrectos. Intente nuevamente.")
    else:
        form = EmpleadoAuthenticationForm(request)
    
    context = {
        'form': form,
        'next': next_page,
        'title': 'Acceso al Sistema'
    }
    return render(request, 'usuarios/login.html', context)


# =============================================================================
# 🚪 VISTA DE LOGOUT
# =============================================================================

@login_required
@require_http_methods(["POST"])  # Solo permitir logout por POST (protección CSRF)
def logout_view(request):
    """
    Cierra la sesión del empleado y registra en auditoría.
    """
    user = request.user
    ip_address = request.META.get('REMOTE_ADDR')
    
    # 📝 Registrar cierre de sesión
    _registrar_log_sesion(request, user, 'CIERRE')
    
    # Cerrar sesión de Django
    logout(request)
    
    messages.info(request, f"Sesión cerrada correctamente. ¡Hasta luego, {user.nombre_corto}!")
    
    return redirect('usuarios:login')


# =============================================================================
# 🏠 DASHBOARD / HOME
# =============================================================================

@login_required
def dashboard_view(request):
    """
    Página principal después del login.
    Muestra información según el rol del empleado.
    """
    user = request.user
    
    context = {
        'user': user,
        'es_admin': user.es_administrador(),
        'es_cajero': user.es_cajero(),
        'es_gerente': user.es_gerente(),
        'puede_facturar': user.puede_facturar(),
        'puede_gestionar_inventario': user.puede_gestionar_inventario(),
        'ultima_sesion': _obtener_ultima_sesion(user),
    }
    
    return render(request, 'usuarios/dashboard.html', context)


# =============================================================================
# 🔑 CAMBIO DE CONTRASEÑA
# =============================================================================

@login_required
def password_change_view(request):
    """Vista para que el empleado cambie su contraseña"""
    from django.contrib.auth.views import PasswordChangeView
    from .forms import EmpleadoPasswordChangeForm
    
    if request.method == 'POST':
        form = EmpleadoPasswordChangeForm(user=request.user, data=request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Contraseña actualizada correctamente.")
            return redirect('usuarios:dashboard')
    else:
        form = EmpleadoPasswordChangeForm(user=request.user)
    
    return render(request, 'usuarios/password_change.html', {'form': form})


# =============================================================================
# 🔄 FUNCIONES AUXILIARES
# =============================================================================

def _registrar_log_sesion(request, user, tipo):
    """
    Registra el inicio o cierre de sesión en el modelo LogSesion.
    """
    try:
        ip_address = request.META.get('REMOTE_ADDR', '0.0.0.0')
        user_agent = request.META.get('HTTP_USER_AGENT', '')[:200]
        
        if tipo == 'INICIO':
            LogSesion.objects.create(
                empleado=user,
                ip_address=ip_address,
                user_agent=user_agent,
                fecha_inicio=timezone.now()
            )
        elif tipo == 'CIERRE':
            # Buscar sesión activa y cerrarla
            sesion_activa = LogSesion.objects.filter(
                empleado=user,
                fecha_cierre__isnull=True
            ).order_by('-fecha_inicio').first()
            
            if sesion_activa:
                sesion_activa.fecha_cierre = timezone.now()
                sesion_activa.save()
                
    except Exception as e:
        # No romper el flujo si falla el logging
        import logging
        logging.error(f"Error registrando log de sesión: {e}")


def _obtener_ultima_sesion(user):
    """Obtiene la última sesión registrada del usuario"""
    return LogSesion.objects.filter(
        empleado=user
    ).order_by('-fecha_inicio').first()