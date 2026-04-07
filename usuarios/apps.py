
from django.apps import AppConfig

class UsuariosConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'usuarios'
    verbose_name = 'Gestión de Usuarios y Empleados'
    
    def ready(self):
        # Importar signals si los necesitas
        #import usuarios.signals
        pass