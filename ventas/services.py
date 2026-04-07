# ventas/services.py
from django.db import transaction
from django.utils import timezone
from .models import Factura, DetalleFactura, SesionCaja

class FacturacionService:
    """
    Servicio para manejar la lógica compleja de facturación.
    Patrón: Service Layer para separar lógica de negocio de las views.
    """
    
    @staticmethod
    @transaction.atomic
    def crear_factura(datos_factura, detalles, empleado):
        """
        Crea una factura completa con sus detalles.
        
        Args:
            datos_factura: Dict con datos de cabecera
            detalles: Lista de dicts [{'producto_id': 1, 'cantidad': 2, 'precio': 10.00}, ...]
            empleado: Instancia de Empleado que realiza la venta
            
        Returns:
            Factura creada
        """
        from inventario.models import Producto
        
        # 1. Crear cabecera de factura
        factura = Factura.objects.create(
            numero_factura=datos_factura['numero_factura'],
            numero_control=datos_factura['numero_control'],
            cliente_id=datos_factura.get('cliente_id'),
            caja_id=datos_factura['caja_id'],
            empleado=empleado,
            estado='FACTURADA'
        )
        
        total_base = 0
        total_impuesto = 0
        
        # 2. Procesar cada detalle
        for item in detalles:
            producto = Producto.objects.select_for_update().get(id=item['producto_id'])
            cantidad = item['cantidad']
            
            # Validar stock
            if producto.stock_actual < cantidad:
                raise ValueError(f"Stock insuficiente para: {producto.descripcion}")
            
            # Usar precio de BD si no se especifica (o si no tiene permiso para modificar)
            precio = item.get('precio_unitario', producto.precio_venta)
            
            # Crear detalle
            detalle = DetalleFactura.objects.create(
                factura=factura,
                producto=producto,
                cantidad=cantidad,
                precio_unitario=precio,
                impuesto_porcentaje=producto.impuesto_porcentaje,
                es_exento=producto.es_exento
            )
            
            # Actualizar totales
            total_base += detalle.subtotal
            total_impuesto += detalle.monto_impuesto_linea
            
            # Actualizar inventario
            producto.actualizar_stock(
                cantidad=cantidad,
                tipo_movimiento='SALIDA',
                empleado=empleado,
                referencia=factura.numero_factura
            )
        
        # 3. Guardar totales en cabecera
        factura.base_imponible = round(total_base, 2)
        factura.monto_impuesto = round(total_impuesto, 2)
        factura.monto_total = round(total_base + total_impuesto, 2)
        factura.fecha_impresion = timezone.now()
        factura.save()
        
        return factura
    
    @staticmethod
    @transaction.atomic
    def anular_factura(factura_id, motivo, empleado):
        """Anula una factura y revierte inventario"""
        from .models import Factura
        
        factura = Factura.objects.select_for_update().get(id=factura_id)
        factura.anular(motivo=motivo, empleado=empleado)
        return factura
    
    @staticmethod
    def obtener_ultimo_numero_fiscal(prefijo='T00'):
        """Obtiene el último número de factura para generar el siguiente"""
        from .models import Factura
        
        ultima = Factura.objects.filter(
            numero_factura__startswith=prefijo
        ).order_by('-numero_factura').first()
        
        if ultima:
            ultimo_numero = int(ultima.numero_factura.split('-')[1])
            return f"{prefijo}-{ultimo_numero + 1:08d}"
        return f"{prefijo}-00000001"