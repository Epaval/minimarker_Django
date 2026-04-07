# ventas/admin.py - FacturaAdmin CORREGIDO

from django.contrib import admin
from django.utils.html import format_html
from .models import Cliente, Caja, Factura, DetalleFactura, SesionCaja, MetodoPago, PagoFactura

# =============================================================================
# 👥 CLIENTE ADMIN
# =============================================================================

@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ['documento', 'nombre_completo', 'telefono', 'activo']
    list_filter = ['tipo_documento', 'activo']
    search_fields = ['documento', 'nombre', 'apellido', 'telefono']
    list_editable = ['activo']


# =============================================================================
# 🏪 CAJA ADMIN
# =============================================================================

@admin.register(Caja)
class CajaAdmin(admin.ModelAdmin):
    list_display = ['numero_caja', 'descripcion', 'numero_impresora_fiscal', 'activa', 'esta_abierta']
    list_filter = ['activa']
    list_editable = ['activa']


# =============================================================================
# 📦 DETALLE FACTURA INLINE
# =============================================================================

class DetalleFacturaInline(admin.TabularInline):
    model = DetalleFactura
    extra = 0
    readonly_fields = ['producto', 'cantidad', 'precio_unitario', 'subtotal', 'monto_impuesto_linea']
    
    def has_add_permission(self, request, obj=None):
        return False  # No permitir agregar desde admin


# =============================================================================
# 💳 PAGO FACTURA INLINE
# =============================================================================

class PagoFacturaInline(admin.TabularInline):
    model = PagoFactura
    extra = 0
    readonly_fields = ['fecha_pago', 'referencia_corta', 'estado']
    
    def has_add_permission(self, request, obj=None):
        return False  # Los pagos se gestionan desde la vista de facturación


# =============================================================================
# 🧾 FACTURA ADMIN (CORREGIDO)
# =============================================================================

@admin.register(Factura)
class FacturaAdmin(admin.ModelAdmin):
    list_display = [
        'numero_factura', 
        'numero_control', 
        'cliente_corto', 
        'caja_numero',
        'empleado_ficha',
        'monto_total', 
        'total_pagado_display',
        'estado', 
        'fecha_registro'
    ]
    list_filter = ['estado', 'caja', 'fecha_registro', 'empleado']
    search_fields = ['numero_factura', 'numero_control', 'cliente__documento', 'cliente__nombre']
    
    # ✅ readonly_fields SOLO con campos reales del modelo o métodos definidos
    readonly_fields = [
        'numero_factura', 
        'numero_control',
        'base_imponible', 
        'monto_impuesto', 
        'monto_total', 
        'fecha_registro', 
        'estado',
        'total_pagado',      # ✅ Propiedad del modelo
        'saldo_pendiente',   # ✅ Propiedad del modelo
        'vuelto',            # ✅ Propiedad del modelo
        'resumen_pagos_html', # ✅ MÉTODO DEFINIDO ABAJO (no 'resumen_pagos')
    ]
    
    inlines = [DetalleFacturaInline, PagoFacturaInline]
    
    fieldsets = (
        ('Datos Fiscales', {
            'fields': ('numero_factura', 'numero_control', 'estado')
        }),
        ('Relaciones', {
            'fields': ('cliente', 'caja', 'empleado')
        }),
        ('Montos', {
            'fields': ('base_imponible', 'monto_impuesto', 'monto_total')
        }),
        ('Pagos', {
            'fields': ('total_pagado', 'saldo_pendiente', 'vuelto', 'resumen_pagos_html')  # ✅ Usar método definido
        }),
        ('Notas', {
            'fields': ('es_nota', 'tipo_nota', 'factura_original', 'observaciones')
        }),
    )
    
    # ✅ MÉTODOS PERSONALIZADOS PARA list_display y readonly_fields
    
    def cliente_corto(self, obj):
        """Retorna información corta del cliente"""
        if obj.cliente:
            return f"{obj.cliente.documento} - {obj.cliente.nombre}"
        return "Público General"
    cliente_corto.short_description = 'Cliente'
    
    def caja_numero(self, obj):
        """Retorna número de caja"""
        return f"Caja #{obj.caja.numero_caja}" if obj.caja else "-"
    caja_numero.short_description = 'Caja'
    
    def empleado_ficha(self, obj):
        """Retorna ficha del empleado"""
        return obj.empleado.ficha if obj.empleado else "-"
    empleado_ficha.short_description = 'Cajero'
    
    def total_pagado_display(self, obj):
        """Muestra el total pagado con color según estado"""
        total_pagado = obj.total_pagado
        if total_pagado >= obj.monto_total:
            return format_html('<span style="color: green;">✅ Bs. {:.2f}</span>', float(total_pagado))
        else:
            return format_html('<span style="color: orange;">⚠️ Bs. {:.2f}</span>', float(total_pagado))
    total_pagado_display.short_description = 'Pagado'
    
    # ✅ MÉTODO PARA MOSTRAR RESUMEN DE PAGOS EN ADMIN (corregido)
    def resumen_pagos_html(self, obj):
        """Muestra resumen de pagos formateado en HTML"""
        if not obj.pagos.exists():
            return "Sin pagos registrados"
        
        html = '<ul style="margin: 0; padding-left: 20px;">'
        for pago in obj.pagos.filter(estado='PROCESADO'):
            ref = f" (***{pago.referencia_corta})" if pago.referencia_operacion else ""
            html += f'<li>{pago.metodo_pago.nombre}: Bs. {pago.monto_pagado:.2f}{ref}</li>'
        html += '</ul>'
        
        if obj.vuelto > 0:
            html += f'<p style="margin: 5px 0 0 0; color: green;"><strong>Vuelto: Bs. {obj.vuelto:.2f}</strong></p>'
        
        return format_html(html)
    resumen_pagos_html.short_description = 'Resumen de Pagos'
    
    # ✅ PERMISOS
    
    def has_change_permission(self, request, obj=None):
        # No permitir editar facturas ya creadas (integridad fiscal)
        return False
    
    def has_delete_permission(self, request, obj=None):
        # Solo admin puede eliminar
        return request.user.is_superuser


# =============================================================================
# 🕐 SESIÓN DE CAJA ADMIN
# =============================================================================

@admin.register(SesionCaja)
class SesionCajaAdmin(admin.ModelAdmin):
    list_display = ['caja', 'cajero', 'fecha_apertura', 'fecha_cierre', 'monto_inicial', 'diferencia']
    list_filter = ['caja', 'cajero', 'fecha_apertura']
    readonly_fields = ['fecha_apertura', 'fecha_cierre', 'monto_final_esperado', 'diferencia']
    
    def has_delete_permission(self, request, obj=None):
        return False  # No permitir eliminar sesiones de caja


# =============================================================================
# 💳 MÉTODO DE PAGO ADMIN
# =============================================================================

@admin.register(MetodoPago)
class MetodoPagoAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'codigo', 'requiere_referencia', 'activo', 'orden']
    list_filter = ['activo', 'requiere_referencia']
    list_editable = ['activo', 'orden']
    search_fields = ['nombre', 'descripcion']
    
    fieldsets = (
        ('Información', {
            'fields': ('codigo', 'nombre', 'descripcion', 'icono')
        }),
        ('Configuración', {
            'fields': ('requiere_referencia', 'activo', 'orden')
        }),
    )


# =============================================================================
# 💰 PAGO FACTURA ADMIN
# =============================================================================

@admin.register(PagoFactura)
class PagoFacturaAdmin(admin.ModelAdmin):
    list_display = ['factura', 'metodo_pago', 'monto_pagado', 'referencia_corta', 'estado', 'fecha_pago']
    list_filter = ['metodo_pago', 'estado', 'fecha_pago']
    search_fields = ['factura__numero_factura', 'referencia_operacion']
    readonly_fields = ['fecha_pago', 'referencia_corta']
    
    def has_add_permission(self, request):
        # Los pagos se crean desde la vista de facturación, no desde admin
        return False