# usuarios/models.py
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
from .validators import validar_ci, validar_ficha, validar_telefono_venezuela

class Empleado(AbstractUser):
    """
    Modelo personalizado de Empleado que extiende AbstractUser.
    Reemplaza el modelo User por defecto de Django.
    """
    
    # =============================================================================
    # 📋 DATOS DE IDENTIFICACIÓN
    # =============================================================================
    
    TIPO_DOCUMENTO_CHOICES = [
        ('V', 'Venezolano'),
        ('E', 'Extranjero'),
        ('J', 'Jurídico'),
        ('G', 'Gubernamental'),
    ]
    
    SEXO_CHOICES = [
        ('M', 'Masculino'),
        ('F', 'Femenino'),
    ]
    
    # Ficha interna de la empresa (única, usada para login alternativo)
    ficha = models.CharField(
        max_length=20,
        unique=True,
        validators=[validar_ficha],
        help_text="Código interno del empleado (ej: EMP001, CAJ01)"
    )
    
    # Cédula o RIF
    tipo_documento = models.CharField(
        max_length=1,
        choices=TIPO_DOCUMENTO_CHOICES,
        default='V',
        help_text="Tipo de documento de identidad"
    )
    
    ci = models.CharField(
        max_length=20,
        unique=True,
        validators=[validar_ci],
        verbose_name="Cédula/RIF",
        help_text="Ej: V-12345678, J-123456789"
    )
    
    # =============================================================================
    # 📞 DATOS DE CONTACTO
    # =============================================================================
    
    telefono = models.CharField(
        max_length=20,
        unique=True,
        validators=[validar_telefono_venezuela],
        help_text="Ej: 0412-1234567, 0212-1234567"
    )
    
    direccion = models.TextField(
        max_length=100,
        blank=True,
        help_text="Dirección de habitación (máx 100 caracteres)"
    )
    
    # =============================================================================
    # 👤 DATOS PERSONALES
    # =============================================================================
    
    sexo = models.CharField(
        max_length=1,
        choices=SEXO_CHOICES,
        blank=True,
        help_text="Sexo del empleado"
    )
    
    # Segundo nombre y segundo apellido (opcionales)
    segundo_nombre = models.CharField(
        max_length=50,
        blank=True,
        help_text="Segundo nombre (opcional)"
    )
    
    segundo_apellido = models.CharField(
        max_length=50,
        blank=True,
        help_text="Segundo apellido (opcional)"
    )
    
    # =============================================================================
    # 🔐 ESTADO Y SEGURIDAD
    # =============================================================================
    
    activo = models.BooleanField(
        default=True,
        help_text="¿El empleado está activo en el sistema?"
    )
    
    fecha_desactivado = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Fecha y hora de desactivación del empleado"
    )
    
    # Fecha de registro (auto, no editable)
    fecha_registro = models.DateTimeField(
        auto_now_add=True,
        help_text="Fecha de creación del registro"
    )
    
    # Última modificación
    fecha_actualizacion = models.DateTimeField(
        auto_now=True,
        help_text="Fecha de última actualización"
    )
    
    # =============================================================================
    # 🎯 METADATOS DEL MODELO
    # =============================================================================
    
    class Meta:
        verbose_name = 'Empleado'
        verbose_name_plural = 'Empleados'
        ordering = ['first_name', 'last_name']
        indexes = [
            models.Index(fields=['ficha'], name='idx_empleado_ficha'),
            models.Index(fields=['ci'], name='idx_empleado_ci'),
            models.Index(fields=['activo'], name='idx_empleado_activo'),
        ]
    
    # =============================================================================
    # 📝 MÉTODOS PERSONALIZADOS
    # =============================================================================
    
    def __str__(self):
        """Representación legible del empleado"""
        return f"{self.ficha} - {self.get_full_name()} ({self.get_tipo_documento_display()}-{self.ci})"
    
    def get_nombre_completo(self):
        """Retorna el nombre completo formateado"""
        nombres = f"{self.first_name} {self.segundo_nombre}".strip()
        apellidos = f"{self.last_name} {self.segundo_apellido}".strip()
        return f"{nombres} {apellidos}".strip()
    
    def activar(self):
        """Activa el empleado"""
        self.activo = True
        self.fecha_desactivado = None
        self.save()
    
    def desactivar(self):
        """Desactiva el empleado con fecha de registro"""
        self.activo = False
        self.fecha_desactivado = timezone.now()
        self.save()
    
    def es_cajero(self):
        """Verifica si el empleado tiene rol de cajero"""
        return self.groups.filter(name='Cajero').exists()
    
    def es_administrador(self):
        """Verifica si el empleado es administrador"""
        return self.groups.filter(name='Administracion').exists()
    
    def es_gerente(self):
        """Verifica si el empleado es gerente de área"""
        return self.groups.filter(name='GerenteArea').exists()
    
    def puede_facturar(self):
        """Verifica si el empleado puede realizar facturación"""
        return self.activo and (self.es_administrador() or self.es_cajero() or self.es_gerente())
    
    def puede_gestionar_inventario(self):
        """Verifica si el empleado puede gestionar inventario"""
        return self.activo and (self.es_administrador() or self.groups.filter(name='Inventario').exists())
    
    def limpiar_password_temporal(self):
        """Método para limpiar contraseñas temporales si las usas"""
        # Implementación futura para reset de password
        pass
    
    @property
    def nombre_corto(self):
        """Retorna el primer nombre para saludos rápidos"""
        return self.first_name.split()[0] if self.first_name else self.username
