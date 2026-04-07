# usuarios/admin.py
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Empleado

class EmpleadoAdmin(UserAdmin):
    """
    Personalización del panel de administración para Empleado.
    Hereda de UserAdmin para mantener la gestión de contraseñas y grupos.
    """
    
    # Campos que se muestran en la lista
    list_display = [
        'ficha', 
        'get_full_name', 
        'ci', 
        'telefono', 
        'activo', 
        'is_staff', 
        'fecha_registro'
    ]
    
    # Filtros laterales
    list_filter = ['activo', 'is_staff', 'is_superuser', 'groups', 'sexo']
    
    # Búsqueda
    search_fields = ['ficha', 'ci', 'first_name', 'last_name', 'email', 'telefono']
    
    # Campos en el formulario de creación
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'ficha', 'ci', 'tipo_documento', 'telefono', 'direccion',
                'first_name', 'last_name', 'segundo_nombre', 'segundo_apellido',
                'sexo', 'email', 'password1', 'password2'
            ),
        }),
        ('Permisos', {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
        }),
    )
    
    # Campos en el formulario de edición
    fieldsets = (
        (None, {'fields': ('ficha', 'ci', 'tipo_documento', 'telefono', 'direccion')}),
        ('Información Personal', {
            'fields': (
                'first_name', 'last_name', 'segundo_nombre', 'segundo_apellido',
                'sexo', 'email'
            )
        }),
        ('Contraseña', {'fields': ('password',)}),
        ('Permisos', {'fields': ('is_active', 'activo', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Fechas', {'fields': ('fecha_registro', 'fecha_actualizacion', 'fecha_desactivado'), 'classes': ('collapse',)}),
    )
    
    # Campos de solo lectura
    readonly_fields = ['fecha_registro', 'fecha_actualizacion', 'fecha_desactivado']
    
    # Ordenamiento
    ordering = ['ficha']
    
    # Acciones masivas
    actions = ['activar_empleados', 'desactivar_empleados']
    
    def activar_empleados(self, request, queryset):
        """Activa múltiples empleados seleccionados"""
        queryset.update(activo=True, fecha_desactivado=None)
        self.message_user(request, f"{queryset.count()} empleados activados exitosamente.")
    activar_empleados.short_description = "Activar empleados seleccionados"
    
    def desactivar_empleados(self, request, queryset):
        """Desactiva múltiples empleados seleccionados"""
        from django.utils import timezone
        queryset.update(activo=False, fecha_desactivado=timezone.now())
        self.message_user(request, f"{queryset.count()} empleados desactivados exitosamente.")
    desactivar_empleados.short_description = "Desactivar empleados seleccionados"

# Registrar el modelo
admin.site.register(Empleado, EmpleadoAdmin)


