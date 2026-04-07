# inventario/admin.py
from django.contrib import admin
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from .models import Producto, Categoria, MovimientoInventario, Proveedor, Compra

class ProductoAdmin(admin.ModelAdmin):
    list_display = ['codigo_barra', 'descripcion', 'categoria', 'precio_venta', 
                    'stock_actual', 'stock_minimo', 'estado_stock', 'activo']
    list_filter = ['activo', 'categoria', 'es_exento']
    search_fields = ['codigo_barra', 'descripcion']
    list_editable = ['stock_actual', 'activo']
    
    fieldsets = (
        ('Información Básica', {
            'fields': ('codigo_barra', 'descripcion', 'categoria', 'ubicacion')
        }),
        ('Precios e Impuestos', {
            'fields': ('costo', 'precio_venta', 'impuesto_porcentaje', 'es_exento')
        }),
        ('Inventario', {
            'fields': ('stock_actual', 'stock_minimo', 'stock_maximo')
        }),
        ('Estado', {
            'fields': ('activo',)
        }),
    )
    
    readonly_fields = ['fecha_creacion', 'fecha_actualizacion']
    
    def estado_stock(self, obj):
        if obj.esta_agotado:
            return mark_safe('<span style="color: red; font-weight: bold;">⛔ AGOTADO</span>')
        elif obj.necesita_reposicion:
            return mark_safe('<span style="color: orange; font-weight: bold;">⚠️ BAJO STOCK</span>')
        else:
            return mark_safe('<span style="color: green; font-weight: bold;">✅ DISPONIBLE</span>')
    estado_stock.short_description = 'Estado'
    estado_stock.admin_order_field = 'stock_actual'

    # 🔁 OPCIÓN 2: Si prefieres seguir usando format_html, hazlo así:
    # def estado_stock(self, obj):
    #     if obj.esta_agotado:
    #         return format_html('<span style="color: red; font-weight: bold;">{}</span>', '⛔ AGOTADO')
    #     elif obj.necesita_reposicion:
    #         return format_html('<span style="color: orange; font-weight: bold;">{}</span>', '⚠️ BAJO STOCK')
    #     else:
    #         return format_html('<span style="color: green; font-weight: bold;">{}</span>', '✅ DISPONIBLE')
    # estado_stock.short_description = 'Estado'
    # estado_stock.admin_order_field = 'stock_actual'

class MovimientoInventarioAdmin(admin.ModelAdmin):
    list_display = ['fecha_movimiento', 'producto', 'tipo', 'cantidad', 
                    'stock_anterior', 'stock_nuevo', 'empleado']
    list_filter = ['tipo', 'fecha_movimiento']
    search_fields = ['producto__codigo_barra', 'producto__descripcion', 'referencia']
    readonly_fields = ['stock_anterior', 'stock_nuevo', 'fecha_movimiento']

class CategoriaAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'get_total_productos', 'activa']
    list_filter = ['activa']
    search_fields = ['nombre']

class ProveedorAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'documento', 'telefono', 'activo']
    list_filter = ['activo', 'tipo_documento']
    search_fields = ['nombre', 'documento']

class CompraAdmin(admin.ModelAdmin):
    list_display = ['numero_factura', 'proveedor', 'fecha_compra', 'total', 'estado']
    list_filter = ['estado', 'fecha_compra']
    search_fields = ['numero_factura', 'proveedor__nombre']

admin.site.register(Producto, ProductoAdmin)
admin.site.register(Categoria, CategoriaAdmin)
admin.site.register(MovimientoInventario, MovimientoInventarioAdmin)
admin.site.register(Proveedor, ProveedorAdmin)
admin.site.register(Compra, CompraAdmin)