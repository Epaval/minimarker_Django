# minimarket/urls.py (principal)
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # 🔐 Autenticación personalizada
    path('', include('usuarios.urls')),
    
    # 📦 Apps del proyecto
    path('inventario/', include('inventario.urls')),  # Crear después
    path('ventas/', include('ventas.urls')),          # Crear después
    path('auditoria/', include('auditoria.urls')),    # Crear después
]

# Servir archivos media en desarrollo
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)