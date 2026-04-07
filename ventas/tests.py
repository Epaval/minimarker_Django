# ventas/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.db import transaction
from django.utils import timezone
from django.contrib import messages
from django.template.loader import render_to_string
import json
import logging
from decimal import Decimal, ROUND_HALF_UP
from django.db.models import Q, Sum, Count
from usuarios.decorators import cajero_required, caja_abierta_required, ajax_login_required, ajax_cajero_required
from .models import Cliente, Caja, Factura, DetalleFactura, SesionCaja, MetodoPago, PagoFactura
from inventario.models import Producto
from usuarios.models import Empleado
from .services import FacturacionService
from .forms import ClienteForm
 

logger = logging.getLogger('ventas')

def decimal_to_float(value):
    """Convierte Decimal a float de forma segura"""
    if value is None:
        return 0.0
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0

def float_to_decimal(value):
    """Convierte float a Decimal de forma segura"""
    if value is None:
        return Decimal('0.00')
    try:
        return Decimal(str(value)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    except (TypeError, ValueError):
        return Decimal('0.00')




# =============================================================================
# 🛒 VISTA PRINCIPAL DE FACTURACIÓN
# =============================================================================

@login_required
@cajero_required
@caja_abierta_required  # ✅ Verifica que tenga caja abierta
def facturar_view(request):
    """
    Vista principal de facturación en caja.
    Renderiza la interfaz con búsqueda de productos y carrito.
    """
    context = {
        'title': 'Facturación',
        'caja': request.sesion_caja.caja,
        'sesion': request.sesion_caja,
    }
    return render(request, 'ventas/facturar.html', context)


# =============================================================================
# 🔍 API: BÚSQUEDA DE PRODUCTOS (AJAX)
# =============================================================================
 

@ajax_login_required
@ajax_cajero_required
def buscar_productos_ajax(request):
    """API AJAX para búsqueda de productos"""
    query = request.GET.get('q', '').strip()
    
    if len(query) < 2:
        return JsonResponse({'resultados': [], 'message': 'Ingrese al menos 2 caracteres'})
    
    try:
        from django.db.models import Q
        from inventario.models import Producto
        
        # ✅ ELIMINAR .only() - dejar solo select_related
        productos = Producto.objects.filter(
            Q(codigo_barra__icontains=query) |
            Q(descripcion__icontains=query),
            activo=True
        ).select_related('categoria')[:20]  # ← Sin .only()
        
        resultados = []
        for prod in productos:
            resultados.append({
                'id': prod.id,
                'codigo_barra': prod.codigo_barra,
                'descripcion': prod.descripcion,
                'precio_venta': decimal_to_float(prod.precio_venta),
                'impuesto_porcentaje': decimal_to_float(prod.impuesto_porcentaje),
                'es_exento': prod.es_exento,
                'stock_actual': prod.stock_actual,
                'stock_minimo': prod.stock_minimo,
                'categoria': str(prod.categoria) if prod.categoria else None  # ← Ahora funciona
            })
        
        return JsonResponse({'success': True, 'resultados': resultados, 'count': len(resultados)})
        
    except Exception as e:
        import logging
        logger = logging.getLogger('ventas')
        logger.error(f'Error en buscar_productos_ajax: {e}', exc_info=True)
        return JsonResponse({'success': False, 'error': f'Error interno: {str(e)}'}, status=500)



@login_required
@cajero_required
def detalle_producto_ajax(request, producto_id):
    """Obtiene detalles completos de un producto específico"""
    try:
        producto = Producto.objects.select_related('categoria').get(
            id=producto_id, 
            activo=True
        )
        
        return JsonResponse({
            'success': True,
            'producto': {
                'id': producto.id,
                'codigo_barra': producto.codigo_barra,
                'descripcion': producto.descripcion,
                'precio_venta': float(producto.precio_venta),
                'costo': float(producto.costo),
                'impuesto_porcentaje': float(producto.impuesto_porcentaje),
                'es_exento': producto.es_exento,
                'stock_actual': producto.stock_actual,
                'margen_ganancia': float(producto.margen_ganancia),
                'precio_con_impuesto': float(producto.precio_con_impuesto)
            }
        })
        
    except Producto.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Producto no encontrado'}, status=404)


# =============================================================================
# 🛒 API: GESTIÓN DEL CARRITO (Session-based)
# =============================================================================

def _obtener_carrito(request):
    """Obtiene el carrito de la sesión del usuario"""
    if 'carrito' not in request.session:
        request.session['carrito'] = []
    return request.session['carrito']

def _guardar_carrito(request, carrito):
    """Guarda el carrito en la sesión y marca como modificado"""
    request.session['carrito'] = carrito
    request.session.modified = True

@login_required
@cajero_required
@require_http_methods(["POST"])
@transaction.atomic
def agregar_al_carrito_ajax(request):
    """Agrega un producto al carrito de la sesión"""
    try:
        data = json.loads(request.body)
        producto_id = data.get('producto_id')
        cantidad = int(data.get('cantidad', 1))
        
        if cantidad < 1:
            return JsonResponse({'success': False, 'error': 'Cantidad inválida'}, status=400)
        
        # Obtener producto con lock para evitar condiciones de carrera
        producto = Producto.objects.select_for_update().get(
            id=producto_id, 
            activo=True
        )
        
        # Validar stock
        if producto.stock_actual < cantidad:
            return JsonResponse({
                'success': False, 
                'error': f'Stock insuficiente. Disponible: {producto.stock_actual}'
            }, status=400)
        
        # Obtener carrito actual
        carrito = _obtener_carrito(request)
        
        # Verificar si el producto ya está en el carrito
        existente = next((item for item in carrito if item['producto_id'] == producto_id), None)
        
        if existente:
            # Actualizar cantidad
            nueva_cantidad = existente['cantidad'] + cantidad
            # Validar stock total
            if producto.stock_actual < nueva_cantidad:
                return JsonResponse({
                    'success': False,
                    'error': f'Stock insuficiente para la cantidad total. Disponible: {producto.stock_actual}'
                }, status=400)
            existente['cantidad'] = nueva_cantidad
            existente['subtotal'] = round(nueva_cantidad * float(producto.precio_venta), 2)
        else:
            # Agregar nuevo item
            carrito.append({
                'producto_id': producto.id,
                'codigo_barra': producto.codigo_barra,
                'descripcion': producto.descripcion,
                'cantidad': cantidad,
                'precio_unitario': float(producto.precio_venta),
                'impuesto_porcentaje': float(producto.impuesto_porcentaje),
                'es_exento': producto.es_exento,
                'subtotal': round(cantidad * float(producto.precio_venta), 2)
            })
        
        _guardar_carrito(request, carrito)
        
        return JsonResponse({
            'success': True,
            'carrito': carrito,
            'total_items': len(carrito)
        })
        
    except Producto.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Producto no encontrado'}, status=404)
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Datos inválidos'}, status=400)
    except Exception as e:
        logger.error(f'Error agregando al carrito: {e}')
        return JsonResponse({'success': False, 'error': 'Error interno del servidor'}, status=500)


@login_required
@cajero_required
@require_http_methods(["DELETE"])
def eliminar_del_carrito_ajax(request, item_id):
    """Elimina un item del carrito por índice"""
    try:
        carrito = _obtener_carrito(request)
        
        if 0 <= item_id < len(carrito):
            carrito.pop(item_id)
            _guardar_carrito(request, carrito)
            
            return JsonResponse({
                'success': True,
                'carrito': carrito
            })
        
        return JsonResponse({'success': False, 'error': 'Item no encontrado'}, status=404)
        
    except Exception as e:
        logger.error(f'Error eliminando del carrito: {e}')
        return JsonResponse({'success': False, 'error': 'Error interno'}, status=500)


@login_required
@cajero_required
@require_http_methods(["POST"])
def actualizar_carrito_ajax(request):
    """Actualiza la cantidad de un item en el carrito"""
    try:
        data = json.loads(request.body)
        item_index = data.get('index')
        nueva_cantidad = int(data.get('cantidad', 1))
        
        if nueva_cantidad < 1:
            return JsonResponse({'success': False, 'error': 'Cantidad mínima es 1'}, status=400)
        
        carrito = _obtener_carrito(request)
        
        if 0 <= item_index < len(carrito):
            item = carrito[item_index]
            producto = Producto.objects.get(id=item['producto_id'], activo=True)
            
            # Validar stock
            if producto.stock_actual < nueva_cantidad:
                return JsonResponse({
                    'success': False,
                    'error': f'Stock insuficiente. Disponible: {producto.stock_actual}'
                }, status=400)
            
            item['cantidad'] = nueva_cantidad
            item['subtotal'] = round(nueva_cantidad * item['precio_unitario'], 2)
            
            _guardar_carrito(request, carrito)
            
            return JsonResponse({
                'success': True,
                'carrito': carrito
            })
        
        return JsonResponse({'success': False, 'error': 'Item no encontrado'}, status=404)
        
    except Exception as e:
        logger.error(f'Error actualizando carrito: {e}')
        return JsonResponse({'success': False, 'error': 'Error interno'}, status=500)


@login_required
@cajero_required
@require_http_methods(["POST"])
def limpiar_carrito_ajax(request):
    """Limpia completamente el carrito"""
    request.session['carrito'] = []
    request.session.modified = True
    return JsonResponse({'success': True, 'carrito': []})


# =============================================================================
# 💰 PROCESAMIENTO DE FACTURA
# =============================================================================

@ajax_login_required
@ajax_cajero_required
@require_http_methods(["POST"])
@transaction.atomic
def procesar_factura_ajax(request):
    """
    Procesa la venta completa con soporte para múltiples métodos de pago.
    """
    try:
        # =====================================================================
        # 1. LEER Y PARSEAR DATOS
        # =====================================================================
        body = request.body.decode('utf-8')
        data = json.loads(body)
        
        items = data.get('items', [])
        cliente_id = data.get('cliente_id')
        numero_control = data.get('numero_control')
        pagos_data = data.get('pagos', [])
        
        logger.info(f'Procesando factura: {len(items)} items, {len(pagos_data)} pagos')
        
        # =====================================================================
        # 2. VALIDACIONES BÁSICAS
        # =====================================================================
        if not items:
            return JsonResponse({'success': False, 'error': 'El carrito está vacío'}, status=400)
        
        if not pagos_data:
            return JsonResponse({'success': False, 'error': 'Debes especificar al menos un método de pago'}, status=400)
        
        if not cliente_id:
            return JsonResponse({'success': False, 'error': 'Debe seleccionar un cliente'}, status=400)        
        
                
        # Verificar sesión de caja abierta
        sesion_caja = SesionCaja.objects.filter(
            cajero=request.user,
            fecha_cierre__isnull=True
        ).select_related('caja').first()
        
        if not sesion_caja:
            return JsonResponse({
                'success': False,
                'error': 'No tienes una sesión de caja abierta'
            }, status=400)
        
        # =====================================================================
        # 3. VALIDAR STOCK Y PREPARAR DATOS DE PRODUCTOS
        # =====================================================================
        productos_data = []
        total_base = Decimal('0.00')
        total_impuesto = Decimal('0.00')
        
        for item in items:
            producto_id = item.get('producto_id')
            cantidad = int(item.get('cantidad', 1))
            
            try:
                producto = Producto.objects.select_for_update().get(
                    id=producto_id,
                    activo=True
                )
            except Producto.DoesNotExist:
                return JsonResponse({
                    'success': False,
                    'error': f'Producto ID {producto_id} no encontrado'
                }, status=404)
            
            if producto.stock_actual < cantidad:
                return JsonResponse({
                    'success': False,
                    'error': f'Stock insuficiente para: {producto.descripcion}'
                }, status=400)
            
            # ✅ CONVERTIR A DECIMAL ANTES DE CALCULAR
            precio_unitario = float_to_decimal(item.get('precio_unitario', producto.precio_venta))
            subtotal = (Decimal(cantidad) * precio_unitario).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            
            if producto.es_exento:
                impuesto_linea = Decimal('0.00')
            else:
                impuesto_linea = (subtotal * (producto.impuesto_porcentaje / Decimal('100'))).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            
            productos_data.append({
                'producto': producto,
                'cantidad': cantidad,
                'precio_unitario': precio_unitario,
                'subtotal': subtotal,
                'impuesto': impuesto_linea,
                'impuesto_porcentaje': producto.impuesto_porcentaje,
                'es_exento': producto.es_exento
            })
            
            total_base += subtotal
            total_impuesto += impuesto_linea
        
        monto_total = (total_base + total_impuesto).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        
        # =====================================================================
        # 4. VALIDAR QUE LOS PAGOS CUBRAN EL TOTAL
        # =====================================================================
        total_pagado = Decimal('0.00')
        for pago in pagos_data:
            total_pagado += float_to_decimal(pago.get('monto_pagado', 0))
        
        if total_pagado < monto_total - Decimal('0.01'):
            return JsonResponse({
                'success': False,
                'error': f'El monto pagado (Bs. {total_pagado}) es menor al total (Bs. {monto_total})'
            }, status=400)
        
        # =====================================================================
        # 5. GENERAR NÚMERO DE FACTURA
        # =====================================================================
        prefijo = f"C{sesion_caja.caja.numero_caja:02d}"
        ultima_factura = Factura.objects.filter(
            numero_factura__startswith=prefijo
        ).order_by('-numero_factura').first()
        
        if ultima_factura:
            ultimo_numero = int(ultima_factura.numero_factura.split('-')[1])
            numero_factura_str = f"{prefijo}-{ultimo_numero + 1:08d}"
        else:
            numero_factura_str = f"{prefijo}-00000001"
        
        numero_control = numero_control or timezone.now().strftime('%Y%m%d%H%M%S')
        
        # =====================================================================
        # 6. CREAR FACTURA
        # =====================================================================
        factura = Factura.objects.create(
            numero_factura=numero_factura_str,
            numero_control=numero_control,
            cliente_id=cliente_id,
            caja=sesion_caja.caja,
            empleado=request.user,
            estado='FACTURADA',
            base_imponible=total_base,
            monto_impuesto=total_impuesto,
            monto_total=monto_total,
            fecha_impresion=timezone.now()
        )
        
        logger.info(f'Factura creada: {factura.numero_factura}')
        
        # =====================================================================
        # 7. CREAR DETALLES DE FACTURA Y ACTUALIZAR INVENTARIO
        # =====================================================================
        for pdata in productos_data:
            producto = pdata['producto']
            
            DetalleFactura.objects.create(
                factura=factura,
                producto=producto,
                cantidad=pdata['cantidad'],
                precio_unitario=pdata['precio_unitario'],
                impuesto_porcentaje=pdata['impuesto_porcentaje'],
                es_exento=pdata['es_exento'],
                subtotal=pdata['subtotal']
            )
            
            producto.stock_actual -= pdata['cantidad']
            producto.save(update_fields=['stock_actual'])
            
            from inventario.models import MovimientoInventario
            MovimientoInventario.objects.create(
                producto=producto,
                empleado=request.user,
                tipo='SALIDA',
                cantidad=pdata['cantidad'],
                stock_anterior=producto.stock_actual + pdata['cantidad'],
                stock_nuevo=producto.stock_actual,
                referencia=factura.numero_factura
            )
        
        # =====================================================================
        # 8. CREAR REGISTROS DE PAGO
        # =====================================================================
        for pago_data in pagos_data:
            try:
                metodo = MetodoPago.objects.get(
                    id=pago_data['metodo_pago_id'],
                    activo=True
                )
            except MetodoPago.DoesNotExist:
                logger.warning(f"Método de pago no encontrado: {pago_data.get('metodo_pago_id')}")
                continue
            
            PagoFactura.objects.create(
                factura=factura,
                metodo_pago=metodo,
                monto_pagado=float_to_decimal(pago_data['monto_pagado']),
                referencia_operacion=pago_data.get('referencia_operacion') or '',
                banco_emisor=pago_data.get('banco_emisor') or '',
                banco_receptor=pago_data.get('banco_receptor') or '',
                estado='PROCESADO'
            )
        
        # =====================================================================
        # 9. LIMPIAR CARRITO Y RETORNAR RESPUESTA
        # =====================================================================
        request.session['carrito'] = []
        request.session.modified = True
        
        vuelto = (total_pagado - monto_total).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        
        logger.info(
            f"✅ Venta completada: {factura.numero_factura} | "
            f"Total: {monto_total} | Pagado: {total_pagado} | Vuelto: {vuelto}"
        )
        
        return JsonResponse({
            'success': True,
            'factura_id': factura.id,
            'numero_factura': factura.numero_factura,
            'monto_total': decimal_to_float(monto_total),
            'total_pagado': decimal_to_float(total_pagado),
            'vuelto': decimal_to_float(vuelto),
            'redirect': f'/ventas/factura/{factura.id}/ticket/'
        })
        
    except json.JSONDecodeError as e:
        logger.error(f'Error parseando JSON: {e}')
        return JsonResponse({'success': False, 'error': 'Datos inválidos'}, status=400)
    
    except Exception as e:
        logger.error(f'Error crítico en procesar_factura_ajax: {e}', exc_info=True)
        return JsonResponse({
            'success': False,
            'error': f'Error al procesar la venta: {str(e)[:100]}'
        }, status=500)


# =============================================================================
# 👥 GESTIÓN DE CLIENTES
# =============================================================================

@login_required
@cajero_required
def lista_clientes_view(request):
    """Lista de clientes para selección"""
    clientes = Cliente.objects.filter(activo=True).order_by('nombre')[:100]
    return render(request, 'ventas/clientes_list.html', {'clientes': clientes})


@login_required
@cajero_required
@require_http_methods(["POST"])
def nuevo_cliente_view(request):
    """API para registrar nuevo cliente desde el modal de facturación"""
    form = ClienteForm(request.POST)
    
    if form.is_valid():
        try:
            cliente = form.save()
            return JsonResponse({
                'success': True,
                'cliente': {
                    'id': cliente.id,
                    'documento': cliente.documento,
                    'nombre': cliente.nombre,
                    'apellido': cliente.apellido,
                    'telefono': cliente.telefono
                }
            })
        except Exception as e:
            logger.error(f'Error guardando cliente: {e}')
            return JsonResponse({'success': False, 'error': 'Error al guardar el cliente'}, status=500)
    
    # Retornar errores de validación
    errores = {field: errors[0] for field, errors in form.errors.items()}
    return JsonResponse({'success': False, 'error': 'Datos inválidos', 'detalles': errores}, status=400)


@ajax_login_required
@ajax_cajero_required
@require_http_methods(["GET"])
def buscar_cliente_ajax(request):
    """
    API AJAX para búsqueda de clientes.
    Retorna JSON con resultados de búsqueda.
    """
    query = request.GET.get('q', '').strip()
    
    if len(query) < 2:
        return JsonResponse({'clientes': []})
    
    try:
        # Búsqueda en múltiples campos
        clientes = Cliente.objects.filter(
            Q(documento__icontains=query) |
            Q(nombre__icontains=query) |
            Q(apellido__icontains=query) |
            Q(telefono__icontains=query) |
            Q(email__icontains=query),
            activo=True
        ).only(
            'id', 'tipo_documento', 'documento', 'nombre', 
            'apellido', 'telefono', 'email'
        )[:15]  # Limitar a 15 resultados
        
        resultados = []
        for cli in clientes:
            resultados.append({
                'id': cli.id,
                'tipo_documento': cli.tipo_documento,
                'documento': cli.documento,
                'nombre': cli.nombre,
                'apellido': cli.apellido,
                'telefono': cli.telefono,
                'email': cli.email,
                'nombre_completo': cli.nombre_completo
            })
        
        return JsonResponse({'clientes': resultados, 'count': len(resultados)})
        
    except Exception as e:
        logger.error(f'Error en buscar_cliente_ajax: {e}', exc_info=True)
        return JsonResponse({
            'success': False,
            'error': 'Error al buscar clientes'
        }, status=500)


@ajax_login_required
@ajax_cajero_required
@require_http_methods(["POST"])
def nuevo_cliente_view(request):
    """
    API AJAX para registrar nuevo cliente desde el modal.
    """
    try:
        form = ClienteForm(request.POST)
        
        if form.is_valid():
            cliente = form.save()
            
            return JsonResponse({
                'success': True,
                'message': 'Cliente registrado exitosamente',
                'cliente': {
                    'id': cliente.id,
                    'tipo_documento': cliente.tipo_documento,
                    'documento': cliente.documento,
                    'nombre': cliente.nombre,
                    'apellido': cliente.apellido,
                    'telefono': cliente.telefono,
                    'email': cliente.email,
                    'nombre_completo': cliente.nombre_completo
                }
            })
        else:
            # Retornar errores de validación
            errores = {}
            for field, errors in form.errors.items():
                errores[field] = errors[0] if errors else 'Campo inválido'
            
            return JsonResponse({
                'success': False,
                'error': 'Datos inválidos',
                'detalles': errores
            }, status=400)
            
    except Exception as e:
        logger.error(f'Error en nuevo_cliente_view: {e}', exc_info=True)
        return JsonResponse({
            'success': False,
            'error': f'Error interno: {str(e)[:100]}'
        }, status=500)


# =============================================================================
# 🧾 TICKET Y HISTORIAL
# =============================================================================

@login_required
@cajero_required
def ticket_factura_view(request, factura_id):
    """
    Vista para generar el ticket de factura en formato térmico.
    Optimizado para impresoras de 80mm.
    """
    # Obtener factura con relaciones
    factura = get_object_or_404(
        Factura.objects.select_related(
            'cliente', 'caja', 'empleado'
        ).prefetch_related(
            'detalles__producto',
            'pagos__metodo_pago'
        ),
        id=factura_id
    )
    
    # Verificar permisos: solo el cajero que la creó o admin puede verla
    if not request.user.es_administrador() and factura.empleado != request.user:
        return HttpResponse('Acceso denegado', status=403)
    
    # Datos para el template
    context = {
        'factura': factura,
        'empresa': {
            'nombre': 'Mini Market C.A.',
            'rif': 'J-12345678-9',
            'direccion': 'Av. Principal, Local 1, Ciudad, Venezuela',
            'telefono': '+58 424-1234567',
            'correo': 'ventas@minimarket.com'
        },
        'para_impresion': True  # Flag para ajustar estilos
    }
    
    # Renderizar template
    return render(request, 'ventas/tickets/factura_ticket.html', context)


# =============================================================================
# 🏪 GESTIÓN DE CAJA
# =============================================================================

@login_required
@cajero_required
def abrir_caja_view(request):
    """Vista para abrir una nueva sesión de caja"""
    if request.method == 'POST':
        caja_id = request.POST.get('caja_id')
        monto_inicial = request.POST.get('monto_inicial', 0)
        
        caja = get_object_or_404(Caja, id=caja_id, activa=True)
        
        # Verificar que no tenga otra sesión abierta
        if SesionCaja.objects.filter(cajero=request.user, fecha_cierre__isnull=True).exists():
            messages.error(request, 'Ya tienes una sesión de caja abierta.')
            return redirect('ventas:facturar')
        
        # Crear nueva sesión
        sesion = SesionCaja.objects.create(
            caja=caja,
            cajero=request.user,
            monto_inicial=monto_inicial
        )
        
        messages.success(request, f'✅ Caja #{caja.numero_caja} abierta exitosamente.')
        return redirect('ventas:facturar')
    
    cajas_disponibles = Caja.objects.filter(activa=True).exclude(
        id__in=SesionCaja.objects.filter(fecha_cierre__isnull=True).values('caja_id')
    )
    
    return render(request, 'ventas/abrir_caja.html', {'cajas': cajas_disponibles})


#================================= CERRAR CAJAS ======================================

@login_required
@cajero_required
def cerrar_caja_view(request):
    """
    Vista para cerrar la sesión de caja actual.
    """
    # Obtener sesión activa del cajero
    sesion_caja = SesionCaja.objects.filter(
        cajero=request.user,
        fecha_cierre__isnull=True
    ).select_related('caja', 'cajero').first()
    
    if not sesion_caja:
        messages.error(request, 'No tienes una sesión de caja abierta.')
        return redirect('ventas:facturar')
    
    # =====================================================================
    # 📊 CALCULAR TOTALES DE VENTAS
    # =====================================================================
    
    # ✅ USAR alias para evitar conflicto con Count
    from django.db.models import Sum as SumAgg, Count as CountAgg
    
    ventas_data = Factura.objects.filter(
        caja=sesion_caja.caja,
        empleado=request.user,
        fecha_registro__gte=sesion_caja.fecha_apertura,
        estado='FACTURADA'
    ).aggregate(
        total=SumAgg('monto_total'),
        cantidad=CountAgg('id')  # ✅ Usar CountAgg para evitar conflicto
    )
    
    total_ventas = ventas_data['total'] or Decimal('0.00')
    total_facturas = ventas_data['cantidad'] or 0
    
    # =====================================================================
    # 📈 VENTAS POR MÉTODO DE PAGO
    # =====================================================================
    
    ventas_por_metodo = PagoFactura.objects.filter(
        factura__caja=sesion_caja.caja,
        factura__empleado=request.user,
        factura__fecha_registro__gte=sesion_caja.fecha_apertura,
        estado='PROCESADO'
    ).values(
        'metodo_pago__nombre'
    ).annotate(
        cantidad=CountAgg('id'),  # ✅ Usar CountAgg
        total=SumAgg('monto_pagado')
    ).order_by('metodo_pago__nombre')
    
    # =====================================================================
    # 💰 CALCULAR MONTO ESPERADO
    # =====================================================================
    monto_esperado = sesion_caja.monto_inicial + total_ventas
    
    # =====================================================================
    # 🔄 PROCESAR FORMULARIO DE CIERRE (POST)
    # =====================================================================
    if request.method == 'POST':
        try:
            from decimal import Decimal, InvalidOperation
            
            monto_final_real_str = request.POST.get('monto_final_real', '0')
            
            # Validar y convertir a Decimal
            try:
                monto_final_real = Decimal(monto_final_real_str)
            except InvalidOperation:
                messages.error(request, 'El monto ingresado no es válido')
                return redirect('ventas:cerrar_caja')
            
            observaciones = request.POST.get('observaciones', '')
            
            if monto_final_real < 0:
                messages.error(request, 'El monto real no puede ser negativo')
                return redirect('ventas:cerrar_caja')
            
            # Calcular diferencia
            diferencia = monto_final_real - monto_esperado
            
            # =================================================================
            # 🔒 CERRAR SESIÓN DE CAJA (ATOMIC)
            # =================================================================
            with transaction.atomic():
                sesion_caja.monto_final_real = monto_final_real
                sesion_caja.monto_final_esperado = monto_esperado
                sesion_caja.diferencia = diferencia
                sesion_caja.observaciones = observaciones
                sesion_caja.fecha_cierre = timezone.now()
                sesion_caja.save()
                
                # Registrar movimiento de cierre en logs si es necesario
                logger.info(
                    f"Caja #{sesion_caja.caja.numero_caja} cerrada por {request.user.ficha}. "
                    f"Esperado: {monto_esperado}, Real: {monto_final_real}, Diferencia: {diferencia}"
                )
            
            # =================================================================
            # 📢 MENSAJES SEGÚN RESULTADO
            # =================================================================
            if diferencia > Decimal('0.01'):
                messages.success(request, f'✅ Caja cerrada. Sobrante: Bs. {diferencia:.2f}')
            elif diferencia < Decimal('-0.01'):
                messages.warning(request, f'⚠️ Caja cerrada. Faltante: Bs. {abs(diferencia):.2f}')
            else:
                messages.success(request, '✅ Caja cerrada. Todo cuadrado perfectamente ✨')
            
            return redirect('usuarios:dashboard')
            
        except Exception as e:
            logger.error(f'Error al cerrar caja: {e}', exc_info=True)
            messages.error(request, f'Error al cerrar caja: {str(e)[:100]}')
            return redirect('ventas:cerrar_caja')
    
    # =====================================================================
    # 📄 RENDERIZAR TEMPLATE (GET)
    # =====================================================================
    context = {
        'sesion_caja': sesion_caja,
        'total_ventas': total_ventas,
        'total_facturas': total_facturas,
        'monto_esperado': monto_esperado,
        'ventas_por_metodo': ventas_por_metodo,
    }
    
    return render(request, 'ventas/cerrar_caja.html', context)


#================================= ESATADO DE LA CAJAS ======================================

@login_required
@cajero_required
def estado_caja_ajax(request):
    """API para verificar estado de la caja del usuario"""
    sesion = SesionCaja.objects.filter(
        cajero=request.user,
        fecha_cierre__isnull=True
    ).select_related('caja').first()
    
    if sesion:
        return JsonResponse({
            'abierta': True,
            'caja': {
                'id': sesion.caja.id,
                'numero': sesion.caja.numero_caja,
                'descripcion': sesion.caja.descripcion
            },
            'apertura': sesion.fecha_apertura.isoformat(),
            'monto_inicial': float(sesion.monto_inicial)
        })
    
    return JsonResponse({'abierta': False})

