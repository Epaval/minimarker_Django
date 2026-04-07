# auditoria/models.py
from django.db import models
from usuarios.models import Empleado
from ventas.models import Caja

class LogCaja(models.Model):
    caja = models.ForeignKey(Caja, on_delete=models.CASCADE)
    cajero = models.ForeignKey(Empleado, on_delete=models.PROTECT)
    fecha_apertura = models.DateTimeField()
    fecha_cierre = models.DateTimeField(null=True, blank=True)
    monto_inicial = models.DecimalField(max_digits=10, decimal_places=2)
    monto_final = models.DecimalField(max_digits=10, decimal_places=2, null=True)

 

class LogSesion(models.Model):
    empleado = models.ForeignKey(
        'usuarios.Empleado',  
        on_delete=models.CASCADE,
        related_name='logs_sesion'
    )
    
    ip_address = models.GenericIPAddressField()
    
    # ✅ AGREGAR ESTE CAMPO:
    user_agent = models.CharField(
        max_length=200,
        blank=True,
        help_text="Navegador/Dispositivo del usuario"
    )
    
    fecha_inicio = models.DateTimeField(auto_now_add=True)
    fecha_cierre = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        verbose_name = 'Log de Sesión'
        verbose_name_plural = 'Logs de Sesión'
        ordering = ['-fecha_inicio']
    
    def __str__(self):
        return f"{self.empleado.ficha} - {self.fecha_inicio}"