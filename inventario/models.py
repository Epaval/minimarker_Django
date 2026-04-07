# inventario/models.py
from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
from usuarios.models import Empleado
from .validators import (
    validar_codigo_barra, 
    validar_precio, 
    validar_porcentaje_impuesto, 
    validar_cantidad
)

class Categoria(models.Model):
    """
    Categorías para organizar productos (Bebidas, Lácteos, Limpieza, etc.)
    """
    nombre = models.CharField(max_length=100, unique=True)
    descripcion = models.TextField(max_length=300, blank=True)
    activa = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Categoría'
        verbose_name_plural = 'Categorías'
        ordering = ['nombre']
    
    def __str__(self):
        return self.nombre
    
    def get_total_productos(self):
        """Retorna la cantidad de productos en esta categoría"""
        return self.productos.count()


class Producto(models.Model):
    """
    Modelo principal de Producto para el mini-market.
    Gestiona información, precios y stock de cada producto.
    """
    
    # =============================================================================
    # 📋 DATOS DE IDENTIFICACIÓN
    # =============================================================================
    
    codigo_barra = models.CharField(
        max_length=50,
        unique=True,
        validators=[validar_codigo_barra],
        db_index=True,  # Índice para búsquedas rápidas en caja
        help_text="Código de barra o código interno del producto"
    )
    
    descripcion = models.CharField(
        max_length=200,
        help_text="Descripción completa del producto"
    )
    
    categoria = models.ForeignKey(
        Categoria,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='productos',
        help_text="Categoría del producto"
    )
    
    # =============================================================================
    # 💰 PRECIOS E IMPUESTOS
    # =============================================================================
    
    costo = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[validar_precio],
        help_text="Costo de adquisición del producto"
    )
    
    precio_venta = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[validar_precio],
        help_text="Precio de venta al público"
    )
    
    impuesto_porcentaje = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=16.00,
        validators=[validar_porcentaje_impuesto],
        help_text="Porcentaje de impuesto (ej: 16.00 para 16%)"
    )
    
    es_exento = models.BooleanField(
        default=False,
        help_text="¿El producto está exento de impuesto?"
    )
    
    # =============================================================================
    # 📦 INVENTARIO
    # =============================================================================
    
    stock_actual = models.IntegerField(
        default=0,
        validators=[validar_cantidad],
        help_text="Cantidad disponible en inventario"
    )
    
    stock_minimo = models.IntegerField(
        default=5,
        validators=[validar_cantidad],
        help_text="Stock mínimo para alertas de reposición"
    )
    
    stock_maximo = models.IntegerField(
        default=1000,
        validators=[validar_cantidad],
        help_text="Stock máximo permitido (opcional)"
    )
    
    ubicacion = models.CharField(
        max_length=50,
        blank=True,
        help_text="Ubicación física en el almacén (ej: Estante A-3)"
    )
    
    # =============================================================================
    # 📊 ESTADO Y METADATOS
    # =============================================================================
    
    activo = models.BooleanField(
        default=True,
        help_text="¿El producto está activo para la venta?"
    )
    
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    # =============================================================================
    # 🎯 METADATOS DEL MODELO
    # =============================================================================
    
    class Meta:
        verbose_name = 'Producto'
        verbose_name_plural = 'Productos'
        ordering = ['descripcion']
        indexes = [
            models.Index(fields=['codigo_barra'], name='idx_producto_codigo'),
            models.Index(fields=['activo'], name='idx_producto_activo'),
            models.Index(fields=['categoria'], name='idx_producto_categoria'),
            models.Index(fields=['stock_actual'], name='idx_producto_stock'),
        ]
    
    # =============================================================================
    # 📝 MÉTODOS PERSONALIZADOS
    # =============================================================================
    
    def __str__(self):
        return f"{self.codigo_barra} - {self.descripcion}"
    
    @property
    def margen_ganancia(self):
        """Calcula el margen de ganancia en porcentaje"""
        if self.costo > 0:
            return ((self.precio_venta - self.costo) / self.costo) * 100
        return 0
    
    @property
    def monto_impuesto(self):
        """Calcula el monto del impuesto por unidad"""
        if self.es_exento:
            return 0
        return self.precio_venta * (self.impuesto_porcentaje / 100)
    
    @property
    def precio_con_impuesto(self):
        """Retorna el precio final con impuesto incluido"""
        return self.precio_venta + self.monto_impuesto
    
    @property
    def necesita_reposicion(self):
        """Verifica si el producto necesita reposición"""
        return self.stock_actual <= self.stock_minimo
    
    @property
    def esta_agotado(self):
        """Verifica si el producto está agotado"""
        return self.stock_actual <= 0
    
    def actualizar_stock(self, cantidad, tipo_movimiento, empleado, referencia=''):
        """
        Actualiza el stock del producto y registra el movimiento.
        
        Args:
            cantidad: Cantidad a agregar o restar
            tipo_movimiento: 'ENTRADA', 'SALIDA', 'AJUSTE'
            empleado: Instancia de Empleado que realiza el movimiento
            referencia: Nro de factura, compra, etc.
        """
        from .models import MovimientoInventario
        
        if tipo_movimiento == 'ENTRADA':
            self.stock_actual += cantidad
        elif tipo_movimiento == 'SALIDA':
            if self.stock_actual < cantidad:
                raise ValueError(f"Stock insuficiente. Disponible: {self.stock_actual}")
            self.stock_actual -= cantidad
        elif tipo_movimiento == 'AJUSTE':
            self.stock_actual = cantidad
        
        self.save()
        
        # Registrar movimiento
        MovimientoInventario.objects.create(
            producto=self,
            empleado=empleado,
            tipo=tipo_movimiento,
            cantidad=cantidad,
            referencia=referencia
        )
    
    def limpiar_datos(self):
        """Limpia datos antes de guardar (método opcional para normalizar)"""
        self.codigo_barra = str(self.codigo_barra).strip().upper()
        self.descripcion = str(self.descripcion).strip()
        if self.ubicacion:
            self.ubicacion = str(self.ubicacion).strip().upper()


class MovimientoInventario(models.Model):
    """
    Historial de todos los movimientos de inventario.
    Cada entrada, salida o ajuste queda registrado aquí.
    """
    
    TIPO_MOVIMIENTO_CHOICES = [
        ('ENTRADA', 'Entrada de Inventario'),
        ('SALIDA', 'Salida por Venta'),
        ('AJUSTE', 'Ajuste de Inventario'),
        ('DEVOLUCION', 'Devolución de Cliente'),
        ('MERMA', 'Merma/Producto Dañado'),
    ]
    
    producto = models.ForeignKey(
        Producto,
        on_delete=models.PROTECT,  # No permitir eliminar producto con movimientos
        related_name='movimientos'
    )
    
    empleado = models.ForeignKey(
        Empleado,
        on_delete=models.PROTECT,
        related_name='movimientos_inventario'
    )
    
    tipo = models.CharField(
        max_length=20,
        choices=TIPO_MOVIMIENTO_CHOICES,
        help_text="Tipo de movimiento de inventario"
    )
    
    cantidad = models.IntegerField(
        validators=[validar_cantidad],
        help_text="Cantidad del movimiento"
    )
    
    stock_anterior = models.IntegerField(
        help_text="Stock antes del movimiento"
    )
    
    stock_nuevo = models.IntegerField(
        help_text="Stock después del movimiento"
    )
    
    fecha_movimiento = models.DateTimeField(auto_now_add=True)
    
    referencia = models.CharField(
        max_length=50,
        blank=True,
        help_text="Nro de factura, compra, o referencia del movimiento"
    )
    
    observaciones = models.TextField(
        max_length=300,
        blank=True,
        help_text="Observaciones adicionales (opcional)"
    )
    
    # =============================================================================
    # 🎯 METADATOS DEL MODELO
    # =============================================================================
    
    class Meta:
        verbose_name = 'Movimiento de Inventario'
        verbose_name_plural = 'Movimientos de Inventario'
        ordering = ['-fecha_movimiento']
        indexes = [
            models.Index(fields=['producto'], name='idx_movimiento_producto'),
            models.Index(fields=['empleado'], name='idx_movimiento_empleado'),
            models.Index(fields=['fecha_movimiento'], name='idx_movimiento_fecha'),
            models.Index(fields=['tipo'], name='idx_movimiento_tipo'),
        ]
    
    # =============================================================================
    # 📝 MÉTODOS PERSONALIZADOS
    # =============================================================================
    
    def __str__(self):
        return f"{self.tipo} - {self.producto.codigo_barra} - {self.cantidad} - {self.fecha_movimiento.strftime('%Y-%m-%d %H:%M')}"
    
    def save(self, *args, **kwargs):
        """
        Sobrescribe el método save para calcular stock_anterior y stock_nuevo
        """
        if not self.pk:  # Solo si es un nuevo registro
            self.stock_anterior = self.producto.stock_actual
            
            if self.tipo == 'ENTRADA' or self.tipo == 'DEVOLUCION':
                self.stock_nuevo = self.stock_anterior + self.cantidad
            elif self.tipo == 'SALIDA' or self.tipo == 'MERMA':
                self.stock_nuevo = self.stock_anterior - self.cantidad
            elif self.tipo == 'AJUSTE':
                self.stock_nuevo = self.cantidad
                self.cantidad = abs(self.cantidad - self.stock_anterior)
        
        super().save(*args, **kwargs)


class Proveedor(models.Model):
    """
    Información de proveedores para gestión de compras.
    """
    
    TIPO_DOCUMENTO_CHOICES = [
        ('V', 'Venezolano'),
        ('E', 'Extranjero'),
        ('J', 'Jurídico'),
        ('G', 'Gubernamental'),
    ]
    
    nombre = models.CharField(max_length=200)
    tipo_documento = models.CharField(
        max_length=1,
        choices=TIPO_DOCUMENTO_CHOICES,
        default='J'
    )
    documento = models.CharField(max_length=20, unique=True)
    telefono = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    direccion = models.TextField(max_length=200)
    activo = models.BooleanField(default=True)
    fecha_registro = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Proveedor'
        verbose_name_plural = 'Proveedores'
        ordering = ['nombre']
    
    def __str__(self):
        return f"{self.nombre} ({self.get_tipo_documento_display()}-{self.documento})"


class Compra(models.Model):
    """
    Registro de compras a proveedores.
    """
    
    ESTADO_CHOICES = [
        ('BORRADOR', 'Borrador'),
        ('CONFIRMADA', 'Confirmada'),
        ('RECIBIDA', 'Recibida'),
        ('CANCELADA', 'Cancelada'),
    ]
    
    proveedor = models.ForeignKey(
        Proveedor,
        on_delete=models.PROTECT,
        related_name='compras'
    )
    
    empleado = models.ForeignKey(
        Empleado,
        on_delete=models.PROTECT,
        related_name='compras_realizadas'
    )
    
    numero_factura = models.CharField(max_length=50, unique=True)
    fecha_compra = models.DateTimeField()
    fecha_registro = models.DateTimeField(auto_now_add=True)
    
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    impuesto = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=10, decimal_places=2)
    
    estado = models.CharField(
        max_length=20,
        choices=ESTADO_CHOICES,
        default='BORRADOR'
    )
    
    observaciones = models.TextField(max_length=300, blank=True)
    
    class Meta:
        verbose_name = 'Compra'
        verbose_name_plural = 'Compras'
        ordering = ['-fecha_compra']
    
    def __str__(self):
        return f"Compra {self.numero_factura} - {self.proveedor.nombre}"
    
    def confirmar_y_recibir(self):
        """
        Confirma la compra y actualiza el inventario.
        Debe ejecutarse dentro de una transacción.
        """
        from django.db import transaction
        
        with transaction.atomic():
            self.estado = 'RECIBIDA'
            self.save()
            
            # Actualizar stock de cada detalle de compra
            for detalle in self.detalles.all():
                detalle.producto.actualizar_stock(
                    cantidad=detalle.cantidad,
                    tipo_movimiento='ENTRADA',
                    empleado=self.empleado,
                    referencia=self.numero_factura
                )
