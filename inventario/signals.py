# inventario/signals.py
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from .models import Producto, MovimientoInventario
from django.core.mail import send_mail
from django.conf import settings

@receiver(pre_save, sender=Producto)
def normalizar_datos_producto(sender, instance, **kwargs):
    """Normaliza datos antes de guardar"""
    instance.limpiar_datos()

@receiver(post_save, sender=Producto)
def alertar_stock_bajo(sender, instance, created, **kwargs):
    """Envía alerta cuando el stock está bajo (solo si no es creación)"""
    if not created and instance.necesita_reposicion:
        # Aquí podrías enviar un email o notificación
        print(f"⚠️ ALERTA: Producto {instance.descripcion} necesita reposición. Stock: {instance.stock_actual}")