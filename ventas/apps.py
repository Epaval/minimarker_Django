# ventas/apps.py
from django.apps import AppConfig

class VentasConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'ventas'
    verbose_name = 'Gestión de Ventas y Facturación'
    
    def ready(self):
        import ventas.signals