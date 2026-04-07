# ventas/signals.py
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from .models import Factura, DetalleFactura

@receiver(pre_save, sender=Factura)
def validar_factura_antes_guardar(sender, instance, **kwargs):
    """Validaciones antes de guardar una factura"""
    # Si es nueva, generar número automático si no se proporcionó
    if not instance.pk and not instance.numero_factura:
        instance.numero_factura = instance.generar_numero_factura()

@receiver(post_save, sender=Factura)
def log_facturacion(sender, instance, created, **kwargs):
    """Registra en logs cuando se crea una factura"""
    if created:
        import logging
        logger = logging.getLogger('ventas')
        logger.info(
            f"Factura creada: {instance.numero_factura} | "
            f"Caja: {instance.caja.numero_caja} | "
            f"Empleado: {instance.empleado.ficha} | "
            f"Total: {instance.monto_total}"
        )