# ventas/urls.py
from django.urls import path
from . import views

app_name = 'ventas'

urlpatterns = [
    # 🛒 Facturación Principal
    path('facturar/', views.facturar_view, name='facturar'),
    
    # 🔍 Búsqueda de Productos (AJAX)
    path('api/productos/buscar/', views.buscar_productos_ajax, name='api_buscar_productos'),
    path('api/productos/<int:producto_id>/', views.detalle_producto_ajax, name='api_detalle_producto'),
    
    # 🛒 Gestión del Carrito (AJAX)
    path('api/carrito/agregar/', views.agregar_al_carrito_ajax, name='api_agregar_carrito'),
    path('api/carrito/actualizar/', views.actualizar_carrito_ajax, name='api_actualizar_carrito'),
    path('api/carrito/eliminar/<int:item_id>/', views.eliminar_del_carrito_ajax, name='api_eliminar_carrito'),
    path('api/carrito/limpiar/', views.limpiar_carrito_ajax, name='api_limpiar_carrito'),
    
    # 💰 Procesamiento de Venta
    path('api/facturar/procesar/', views.procesar_factura_ajax, name='api_procesar_factura'),
    
    # 👥 Clientes
    path('clientes/', views.lista_clientes_view, name='clientes'),
    path('clientes/nuevo/', views.nuevo_cliente_view, name='nuevo_cliente'),
    path('api/clientes/buscar/', views.buscar_cliente_ajax, name='api_buscar_cliente'),
    
    # 🧾 Historial y Tickets
    #path('historial/', views.historial_facturas_view, name='historial'),
    path('factura/<int:factura_id>/ticket/', views.ticket_factura_view, name='ticket_factura'),
    
    # 🏪 Gestión de Caja
    path('caja/abrir/', views.abrir_caja_view, name='abrir_caja'),
    path('caja/cerrar/', views.cerrar_caja_view, name='cerrar_caja'),
    path('caja/estado/', views.estado_caja_ajax, name='api_estado_caja'),
]