# usuarios/urls.py
from django.urls import path, include
from django.shortcuts import redirect
from . import views

app_name = 'usuarios'

# Vista simple para redirigir raíz
def home_redirect(request):
    """Redirige la raíz del sitio al login o dashboard según estado de auth"""
    if request.user.is_authenticated:
        return redirect('usuarios:dashboard')
    return redirect('usuarios:login')

urlpatterns = [
    # 🏠 Ruta raíz - REDIRECCIÓN INTELIGENTE
    path('', home_redirect, name='home'),
    
    # 🔐 Autenticación
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    
    # 🔑 Gestión de contraseña
    path('password-change/', views.password_change_view, name='password_change'),
]