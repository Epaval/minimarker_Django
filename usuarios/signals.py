# usuarios/signals.py
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from django.utils import timezone

Empleado = get_user_model()

# =============================================================================
# 📡 SEÑALES PARA AUDITORÍA Y AUTOMATIZACIÓN
# =============================================================================

@receiver(pre_save, sender=Empleado)
def verificar_desactivacion_empleado(sender, instance, **kwargs):
    """
    Señal que se ejecuta antes de guardar un empleado.
    Si se desactiva, registra la fecha automáticamente.
    """
    if not instance.activo and instance.pk:  # Solo si ya existe en BD
        try:
            old_instance = Empleado.objects.get(pk=instance.pk)
            if old_instance.activo and not instance.activo:
                # Se está desactivando ahora
                instance.fecha_desactivado = timezone.now()
        except Empleado.DoesNotExist:
            pass

@receiver(post_save, sender=Empleado)
def log_creacion_empleado(sender, instance, created, **kwargs):
    """
    Señal que se ejecuta después de guardar un empleado.
    Registra en logs cuando se crea un nuevo empleado.
    """
    if created:
        from auditoria.models import LogSesion  # Importación diferida
        # Aquí podrías crear un registro en LogSesion o en un log de auditoría
        print(f"✅ Nuevo empleado creado: {instance.ficha} - {instance.get_full_name()}")

# =============================================================================
# 📝 PRÓXIMAS SEÑALES SUGERIDAS (Para implementar después)
# =============================================================================

# - Enviar email de bienvenida cuando se crea un empleado
# - Validar que la ficha sea única antes de guardar
# - Actualizar logs de auditoría cuando se cambian permisos
# - Notificar al administrador cuando se desactiva un usuario con rol crítico