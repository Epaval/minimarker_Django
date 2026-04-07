# ventas/models.py
from django.db import models, transaction
from django.utils import timezone
from django.core.validators import MinValueValidator, RegexValidator
from usuarios.models import Empleado
from inventario.models import Producto
from .validators import (
    validar_documento_cliente,
    validar_telefono_venezuela,
    validar_numero_fiscal,
    validar_numero_control,
    validar_monto_monetario
)

# =============================================================================
# 👥 MODELO CLIENTE
# =============================================================================

class Cliente(models.Model):
    """
    Clientes del mini-market (personas naturales o jurídicas)
    """
    
    TIPO_DOCUMENTO_CHOICES = [
        ('V', 'Venezolano'),
        ('E', 'Extranjero'),
        ('J', 'Jurídico'),
        ('G', 'Gubernamental'),
    ]
    
    # Datos de identificación
    tipo_documento = models.CharField(
        max_length=1,
        choices=TIPO_DOCUMENTO_CHOICES,
        default='V',
        help_text="Tipo de documento"
    )
    
    documento = models.CharField(
        max_length=20,
        unique=True,
        validators=[validar_documento_cliente],
        verbose_name="CI/RIF",
        help_text="Ej: V-12345678, J-123456789"
    )
    
    # Nombre: si es natural (V/E) lleva apellido, si es jurídico (J/G) solo nombre
    nombre = models.CharField(max_length=100, help_text="Nombre o Razón Social")
    
    apellido = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text="Apellido (solo para personas naturales V/E)"
    )
    
    # Contacto
    telefono = models.CharField(
        max_length=20,
        unique=True,
        validators=[validar_telefono_venezuela],
        help_text="Teléfono de contacto"
    )
    
    email = models.EmailField(
        blank=True,
        null=True,
        help_text="Correo electrónico (opcional)"
    )
    
    direccion = models.CharField(
        max_length=100,
        blank=True,
        help_text="Dirección (máx 100 caracteres)"
    )
    
    # Metadata
    fecha_registro = models.DateTimeField(auto_now_add=True)
    activo = models.BooleanField(default=True)
    
    class Meta:
        verbose_name = 'Cliente'
        verbose_name_plural = 'Clientes'
        ordering = ['nombre']
        indexes = [
            models.Index(fields=['documento'], name='idx_cliente_documento'),
            models.Index(fields=['telefono'], name='idx_cliente_telefono'),
            models.Index(fields=['activo'], name='idx_cliente_activo'),
        ]
    
    def __str__(self):
        doc_completo = f"{self.get_tipo_documento_display()}-{self.documento}"
        return f"{doc_completo} - {self.nombre}"
    
    @property
    def nombre_completo(self):
        """Retorna nombre completo formateado"""
        if self.tipo_documento in ['V', 'E'] and self.apellido:
            return f"{self.nombre} {self.apellido}"
        return self.nombre
    
    @property
    def es_juridico(self):
        """Verifica si es cliente jurídico"""
        return self.tipo_documento in ['J', 'G']
    
    def save(self, *args, **kwargs):
        """Limpia y valida datos antes de guardar"""
        self.documento = str(self.documento).strip().upper()
        self.nombre = str(self.nombre).strip()
        if self.apellido:
            self.apellido = str(self.apellido).strip()
        # Si es jurídico, no requiere apellido
        if self.es_juridico:
            self.apellido = None
        super().save(*args, **kwargs)


# =============================================================================
# 🏪 MODELO CAJA REGISTRADORA
# =============================================================================

class Caja(models.Model):
    """
    Cajas registradoras del mini-market
    """
    
    numero_caja = models.IntegerField(
        unique=True,
        help_text="Número identificador de la caja (1, 2, 3...)"
    )
    
    descripcion = models.CharField(
        max_length=100,
        blank=True,
        help_text="Descripción opcional (ej: 'Caja Principal')"
    )
    
    numero_impresora_fiscal = models.CharField(
        max_length=50,
        unique=True,
        help_text="Número de serie de la impresora fiscal"
    )
    
    activa = models.BooleanField(
        default=True,
        help_text="¿La caja está operativa?"
    )
    
    fecha_registro = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Caja Registradora'
        verbose_name_plural = 'Cajas Registradoras'
        ordering = ['numero_caja']
    
    def __str__(self):
        estado = "✅" if self.activa else "❌"
        return f"{estado} Caja #{self.numero_caja} - {self.descripcion or 'Sin descripción'}"
    
    @property
    def esta_abierta(self):
        """Verifica si la caja tiene una sesión activa"""
        return self.sesiones_caja.filter(fecha_cierre__isnull=True).exists()
    
    def obtener_sesion_activa(self):
        """Retorna la sesión de caja activa o None"""
        return self.sesiones_caja.filter(fecha_cierre__isnull=True).first()


# =============================================================================
# 🧾 MODELO FACTURA (CABECERA)
# =============================================================================

class Factura(models.Model):
    """
    Cabecera de factura fiscal venezolana
    """
    
    ESTADO_FACTURA_CHOICES = [
        ('BORRADOR', 'Borrador'),
        ('FACTURADA', 'Facturada'),
        ('ANULADA', 'Anulada'),
        ('NOTA_CREDITO', 'Nota de Crédito'),
        ('NOTA_DEBITO', 'Nota de Débito'),
    ]
    
    # =============================================================================
    # 📋 DATOS FISCALES OBLIGATORIOS
    # =============================================================================
    
    numero_factura = models.CharField(
        max_length=20,
        unique=True,
        validators=[validar_numero_fiscal],
        help_text="Formato: T00-00000001"
    )
    
    numero_control = models.CharField(
        max_length=12,
        validators=[validar_numero_control],
        help_text="Número de control fiscal (8-12 dígitos)"
    )
    
    # =============================================================================
    # 🔗 RELACIONES
    # =============================================================================
    
    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='facturas',
        help_text="Cliente (opcional para ventas a público general)"
    )
    
    caja = models.ForeignKey(
        Caja,
        on_delete=models.PROTECT,
        related_name='facturas'
    )
    
    empleado = models.ForeignKey(
        Empleado,
        on_delete=models.PROTECT,
        related_name='facturas_emitidas'
    )
    
    # =============================================================================
    # 💰 MONTOS Y CÁLCULOS FISCALES
    # =============================================================================
    
    base_imponible = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[validar_monto_monetario],
        default=0,
        help_text="Subtotal antes de impuestos"
    )
    
    monto_impuesto = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[validar_monto_monetario],
        default=0,
        help_text="Monto total de impuestos (16% IVA)"
    )
    
    monto_total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[validar_monto_monetario],
        help_text="Total a pagar (base + impuesto)"
    )
    
    # =============================================================================
    # 📝 NOTAS DE CRÉDITO/DÉBITO
    # =============================================================================
    
    es_nota = models.BooleanField(
        default=False,
        help_text="¿Es una nota de crédito o débito?"
    )
    
    tipo_nota = models.CharField(
        max_length=20,
        choices=[('CREDITO', 'Crédito'), ('DEBITO', 'Débito')],
        blank=True,
        null=True,
        help_text="Tipo de nota (si aplica)"
    )
    
    factura_original = models.ForeignKey(
        'self',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='notas_asociadas',
        help_text="Factura original que genera esta nota"
    )
    
    # =============================================================================
    # 📊 ESTADO Y METADATOS
    # =============================================================================
    
    estado = models.CharField(
        max_length=20,
        choices=ESTADO_FACTURA_CHOICES,
        default='FACTURADA'
    )
    
    fecha_registro = models.DateTimeField(auto_now_add=True)
    fecha_impresion = models.DateTimeField(null=True, blank=True)
    
    observaciones = models.TextField(max_length=300, blank=True)
    
    # =============================================================================
    # 🎯 METADATOS DEL MODELO
    # =============================================================================
    
    class Meta:
        verbose_name = 'Factura'
        verbose_name_plural = 'Facturas'
        ordering = ['-fecha_registro']
        indexes = [
            models.Index(fields=['numero_factura'], name='idx_factura_numero'),
            models.Index(fields=['numero_control'], name='idx_factura_control'),
            models.Index(fields=['fecha_registro'], name='idx_factura_fecha'),
            models.Index(fields=['cliente', 'estado'], name='idx_factura_cliente'),
            models.Index(fields=['caja', 'fecha_registro'], name='idx_factura_caja'),
        ]
    
    # =============================================================================
    # 📝 MÉTODOS PERSONALIZADOS
    # =============================================================================
    
    def __str__(self):
        return f"{self.numero_factura} - {self.monto_total} - {self.fecha_registro.strftime('%Y-%m-%d')}"
    
    def calcular_totales(self):
        """
        Calcula base_imponible, monto_impuesto y monto_total
        desde los detalles de la factura.
        """
        total_base = 0
        total_impuesto = 0
        
        for detalle in self.detalles.all():
            subtotal = detalle.cantidad * detalle.precio_unitario
            impuesto = subtotal * (detalle.impuesto_porcentaje / 100) if not detalle.es_exento else 0
            
            total_base += subtotal
            total_impuesto += impuesto
        
        self.base_imponible = round(total_base, 2)
        self.monto_impuesto = round(total_impuesto, 2)
        self.monto_total = round(total_base + total_impuesto, 2)
    
    def anular(self, motivo, empleado):
        """
        Anula la factura y registra el motivo.
        Debe ejecutarse dentro de una transacción.
        """
        if self.estado != 'FACTURADA':
            raise ValueError(f"No se puede anular una factura en estado {self.estado}")
        
        self.estado = 'ANULADA'
        self.observaciones = f"ANULADA: {motivo} | Por: {empleado.ficha}"
        self.save()
        
        # Revertir stock de los productos vendidos
        for detalle in self.detalles.all():
            detalle.producto.actualizar_stock(
                cantidad=detalle.cantidad,
                tipo_movimiento='ENTRADA',  # Devuelve al inventario
                empleado=empleado,
                referencia=f"ANULACION-{self.numero_factura}"
            )
    
    def generar_numero_factura(self, prefijo='T00'):
        """
        Genera el próximo número de factura secuencial.
        Ej: T00-00000001, T00-00000002...
        """
        ultima = Factura.objects.filter(
            numero_factura__startswith=prefijo
        ).order_by('-numero_factura').first()
        
        if ultima:
            # Extraer número y aumentar
            ultimo_numero = int(ultima.numero_factura.split('-')[1])
            nuevo_numero = ultimo_numero + 1
        else:
            nuevo_numero = 1
        
        return f"{prefijo}-{nuevo_numero:08d}"
    
    @property
    def monto_total_con_formato(self):
        """Retorna el monto total formateado para Venezuela"""
        return f"Bs. {self.monto_total:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')

    # =============================================================================
    # 💳 PROPIEDADES DE PAGO (agregar al final del modelo Factura)
    # =============================================================================
    
    @property
    def total_pagado(self):
        """Calcula el monto total pagado en todos los pagos asociados"""
        from django.db.models import Sum
        total = self.pagos.filter(estado='PROCESADO').aggregate(
            total=Sum('monto_pagado')
        )['total']
        return total or 0
    
    @property
    def saldo_pendiente(self):
        """Calcula el monto restante por pagar"""
        return max(0, self.monto_total - self.total_pagado)
    
    @property
    def vuelto(self):
        """Calcula el vuelto si se pagó de más"""
        return max(0, self.total_pagado - self.monto_total)
    
    @property
    def esta_pagada_completo(self):
        """Verifica si la factura está completamente pagada"""
        return self.total_pagado >= self.monto_total
    
    @property
    def tiene_pagos_mixtos(self):
        """Verifica si se usaron múltiples métodos de pago"""
        return self.pagos.filter(estado='PROCESADO').values('metodo_pago').distinct().count() > 1
    
    @property
    def resumen_pagos_ticket(self):
        """Retorna resumen de pagos formateado para ticket"""
        if not self.pagos.exists():
            return []
        
        resumen = []
        for pago in self.pagos.filter(estado='PROCESADO'):
            ref = f" (***{pago.referencia_corta})" if pago.referencia_operacion else ""
            resumen.append({
                'metodo': pago.metodo_pago.nombre,
                'monto': pago.monto_pagado,
                'referencia': ref
            })
        return resumen 

# =============================================================================
# 📦 MODELO DETALLE DE FACTURA (LÍNEAS)
# =============================================================================

class DetalleFactura(models.Model):
    """
    Líneas de detalle de una factura (productos vendidos)
    """
    
    factura = models.ForeignKey(
        Factura,
        on_delete=models.CASCADE,
        related_name='detalles'
    )
    
    producto = models.ForeignKey(
        Producto,
        on_delete=models.PROTECT,
        related_name='detalles_venta'
    )
    
    cantidad = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        help_text="Cantidad vendida"
    )
    
    precio_unitario = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[validar_monto_monetario],
        help_text="Precio al momento de la venta (se congela)"
    )
    
    impuesto_porcentaje = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=16.00,
        help_text="Porcentaje de impuesto aplicado"
    )
    
    es_exento = models.BooleanField(
        default=False,
        help_text="¿Este producto estaba exento de impuesto?"
    )
    
    subtotal = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[validar_monto_monetario],
        help_text="cantidad × precio_unitario"
    )
    
    # =============================================================================
    # 🎯 METADATOS DEL MODELO
    # =============================================================================
    
    class Meta:
        verbose_name = 'Detalle de Factura'
        verbose_name_plural = 'Detalles de Factura'
        ordering = ['id']
    
    def __str__(self):
        return f"{self.cantidad}x {self.producto.descripcion} - Bs. {self.subtotal}"
    
    def save(self, *args, **kwargs):
        """Calcula automáticamente el subtotal antes de guardar"""
        if not self.subtotal:
            self.subtotal = round(self.cantidad * self.precio_unitario, 2)
        super().save(*args, **kwargs)
    
    @property
    def monto_impuesto_linea(self):
        """Calcula el impuesto de esta línea"""
        if self.es_exento:
            return 0
        return round(self.subtotal * (self.impuesto_porcentaje / 100), 2)
    
    @property
    def total_con_impuesto(self):
        """Retorna subtotal + impuesto de esta línea"""
        return round(self.subtotal + self.monto_impuesto_linea, 2)


# =============================================================================
# 🕐 MODELO SESIÓN DE CAJA (Apertura/Cierre)
# =============================================================================

class SesionCaja(models.Model):
    """
    Registro de apertura y cierre de cada turno de caja
    """
    
    caja = models.ForeignKey(
        Caja,
        on_delete=models.CASCADE,
        related_name='sesiones_caja'
    )
    
    cajero = models.ForeignKey(
        Empleado,
        on_delete=models.PROTECT,
        related_name='sesiones_caja'
    )
    
    fecha_apertura = models.DateTimeField(auto_now_add=True)
    fecha_cierre = models.DateTimeField(null=True, blank=True)
    
    # Fondos
    monto_inicial = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text="Fondo fijo al abrir la caja"
    )
    
    monto_final_esperado = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Calculado automáticamente: inicial + ventas"
    )
    
    monto_final_real = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Conteo físico al cerrar"
    )
    
    diferencia = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="monto_final_real - monto_final_esperado"
    )
    
    observaciones_cierre = models.TextField(max_length=300, blank=True)
    
    class Meta:
        verbose_name = 'Sesión de Caja'
        verbose_name_plural = 'Sesiones de Caja'
        ordering = ['-fecha_apertura']
    
    def __str__(self):
        return f"Caja #{self.caja.numero_caja} - {self.cajero.ficha} - {self.fecha_apertura.strftime('%Y-%m-%d %H:%M')}"
    
    @property
    def esta_abierta(self):
        return self.fecha_cierre is None
    
    @property
    def total_ventas(self):
        """Calcula el total vendido en esta sesión"""
        from django.db.models import Sum
        total = Factura.objects.filter(
            caja=self.caja,
            empleado=self.cajero,
            fecha_registro__gte=self.fecha_apertura,
            estado='FACTURADA'
        ).aggregate(total=Sum('monto_total'))
        return total['total'] or 0
    
    def cerrar(self, monto_final_real, observaciones=''):
        """
        Cierra la sesión y calcula diferencias.
        """
        if not self.esta_abierta:
            raise ValueError("La sesión ya está cerrada")
        
        self.fecha_cierre = timezone.now()
        self.monto_final_real = monto_final_real
        self.monto_final_esperado = self.monto_inicial + self.total_ventas
        self.diferencia = self.monto_final_real - self.monto_final_esperado
        self.observaciones_cierre = observaciones
        self.save()
        
        return {
            'esperado': self.monto_final_esperado,
            'real': self.monto_final_real,
            'diferencia': self.diferencia,
            'ventas': self.total_ventas
        }
    

# =============================================================================
# 💳 MODELO: MÉTODOS DE PAGO (CATÁLOGO)
# =============================================================================

class MetodoPago(models.Model):
    """
    Catálogo de métodos de pago disponibles en el sistema.
    Datos estáticos que se configuran una vez.
    """
    
    CODIGO_PAGO_CHOICES = [
        ('EFECTIVO', 'Efectivo'),
        ('TARJETA', 'Tarjeta de Crédito/Débito'),
        ('PAGO_MOVIL', 'Pago Móvil'),
        ('TRANSFERENCIA', 'Transferencia Bancaria'),
        ('BIO_PAGO', 'Bio Pago'),
        ('ZELLE', 'Zelle'),
        ('OTRO', 'Otro'),
    ]
    
    codigo = models.CharField(
        max_length=20,
        choices=CODIGO_PAGO_CHOICES,
        unique=True,
        help_text="Código interno del método de pago"
    )
    
    nombre = models.CharField(
        max_length=50,
        unique=True,
        help_text="Nombre visible para el usuario"
    )
    
    descripcion = models.TextField(
        max_length=200,
        blank=True,
        help_text="Descripción opcional del método"
    )
    
    requiere_referencia = models.BooleanField(
        default=False,
        help_text="¿Requiere número de operación/referencia?"
    )
    
    activo = models.BooleanField(
        default=True,
        help_text="¿El método está disponible para usar?"
    )
    
    icono = models.CharField(
        max_length=50,
        blank=True,
        help_text="Clase de icono Bootstrap (ej: bi-cash, bi-credit-card)"
    )
    
    orden = models.PositiveSmallIntegerField(
        default=0,
        help_text="Orden de visualización en el formulario"
    )
    
    class Meta:
        verbose_name = 'Método de Pago'
        verbose_name_plural = 'Métodos de Pago'
        ordering = ['orden', 'nombre']
    
    def __str__(self):
        return f"{self.nombre} ({self.get_codigo_display()})"
    
    @property
    def es_efectivo(self):
        """Verifica si es efectivo"""
        return self.codigo == 'EFECTIVO'


# =============================================================================
# 💰 MODELO: PAGO DE FACTURA (TRANSACCIONES REALES)
# =============================================================================

class PagoFactura(models.Model):
    """
    Registro de cada pago realizado contra una factura.
    Permite pagos mixtos (ej: 50% efectivo + 50% tarjeta).
    """
    
    ESTADO_PAGO_CHOICES = [
        ('PENDIENTE', 'Pendiente'),
        ('PROCESADO', 'Procesado'),
        ('RECHAZADO', 'Rechazado'),
        ('REVERSADO', 'Reversado'),
    ]
    
    # =============================================================================
    # 🔗 RELACIONES
    # =============================================================================
    
    factura = models.ForeignKey(
        'Factura',
        on_delete=models.CASCADE,
        related_name='pagos',
        help_text="Factura asociada a este pago"
    )
    
    metodo_pago = models.ForeignKey(
        MetodoPago,
        on_delete=models.PROTECT,
        related_name='pagos_realizados',
        help_text="Método utilizado para este pago"
    )
    
    # =============================================================================
    # 💰 DATOS DEL PAGO
    # =============================================================================
    
    monto_pagado = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[validar_monto_monetario, MinValueValidator(0.01)],
        help_text="Monto pagado con este método"
    )
    
    # =============================================================================
    # 🔢 REFERENCIA DE OPERACIÓN (para métodos no-efectivo)
    # =============================================================================
    
    referencia_operacion = models.CharField(
        max_length=50,
        blank=True,
        validators=[RegexValidator(
            regex=r'^[A-Za-z0-9\-]{6,50}$',
            message='Referencia debe tener 6-50 caracteres alfanuméricos'
        )],
        help_text="Últimos 6+ dígitos de la operación (requerido si no es efectivo)"
    )
    
    banco_emisor = models.CharField(
        max_length=50,
        blank=True,
        help_text="Banco de origen (para transferencias/pago móvil)"
    )
    
    banco_receptor = models.CharField(
        max_length=50,
        blank=True,
        help_text="Banco de destino (para transferencias/pago móvil)"
    )
    
    # =============================================================================
    # 📊 ESTADO Y METADATOS
    # =============================================================================
    
    estado = models.CharField(
        max_length=20,
        choices=ESTADO_PAGO_CHOICES,
        default='PROCESADO',
        help_text="Estado actual del pago"
    )
    
    fecha_pago = models.DateTimeField(
        auto_now_add=True,
        help_text="Fecha y hora del pago"
    )
    
    observaciones = models.TextField(
        max_length=200,
        blank=True,
        help_text="Observaciones adicionales"
    )
    
    # =============================================================================
    # 🎯 METADATOS DEL MODELO
    # =============================================================================
    
    class Meta:
        verbose_name = 'Pago de Factura'
        verbose_name_plural = 'Pagos de Factura'
        ordering = ['-fecha_pago']
        indexes = [
            models.Index(fields=['factura'], name='idx_pago_factura'),
            models.Index(fields=['metodo_pago'], name='idx_pago_metodo'),
            models.Index(fields=['estado'], name='idx_pago_estado'),
            models.Index(fields=['fecha_pago'], name='idx_pago_fecha'),
        ]
    
    # =============================================================================
    # 📝 MÉTODOS PERSONALIZADOS
    # =============================================================================
    
    def __str__(self):
        return f"{self.metodo_pago.nombre} - Bs. {self.monto_pagado} - {self.estado}"
    
    def clean(self):
        """Validaciones antes de guardar"""
        from django.core.exceptions import ValidationError
        
        # Validar que el monto no exceda el total de la factura
        if self.factura and self.monto_pagado > self.factura.monto_total:
            # Permitir sobrepago solo si es el único pago (para cálculo de vuelto)
            total_pagos = PagoFactura.objects.filter(factura=self.factura).exclude(pk=self.pk).aggregate(
                total=models.Sum('monto_pagado')
            )['total'] or 0
            
            if total_pagos + self.monto_pagado > self.factura.monto_total * 1.5:  # Máximo 50% de sobrepago
                raise ValidationError({
                    'monto_pagado': 'El monto pagado excede el total de la factura en más del 50%'
                })
        
        # Validar referencia para métodos que la requieren
        if self.metodo_pago.requiere_referencia and not self.referencia_operacion:
            raise ValidationError({
                'referencia_operacion': f'{self.metodo_pago.nombre} requiere número de operación'
            })
        
        # Validar que la referencia tenga al menos 6 caracteres si se proporciona
        if self.referencia_operacion and len(self.referencia_operacion) < 6:
            raise ValidationError({
                'referencia_operacion': 'La referencia debe tener al menos 6 caracteres'
            })
    
    def save(self, *args, **kwargs):
        """Aplica validaciones y normaliza datos antes de guardar"""
        # Normalizar referencia a mayúsculas
        if self.referencia_operacion:
            self.referencia_operacion = self.referencia_operacion.strip().upper()
        
        # Si es efectivo, limpiar campos de referencia
        if self.metodo_pago.es_efectivo:
            self.referencia_operacion = ''
            self.banco_emisor = ''
            self.banco_receptor = ''
        
        # Auto-establecer estado si es nuevo
        if not self.pk and not self.estado:
            self.estado = 'PROCESADO'
        
        self.full_clean()  # Ejecutar validaciones de clean()
        super().save(*args, **kwargs)
    
    @property
    def referencia_corta(self):
        """Retorna los últimos 6 dígitos de la referencia para mostrar"""
        if not self.referencia_operacion:
            return 'N/A'
        ref = self.referencia_operacion.replace('-', '')
        return ref[-6:] if len(ref) >= 6 else ref
    
    @property
    def es_completo(self):
        """Verifica si este pago cubre el total de la factura"""
        return self.monto_pagado >= self.factura.monto_total if self.factura else False

