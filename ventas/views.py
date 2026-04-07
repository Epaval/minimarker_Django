# ventas/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_http_methods
from django.db import transaction
from django.db.models import Q, Sum, Count
from django.utils import timezone
from django.contrib import messages
import json
import logging
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from usuarios.decorators import (
    cajero_required, caja_abierta_required,
    ajax_login_required, ajax_cajero_required
)
from .models import (
    Cliente, Caja, Factura, DetalleFactura,
    SesionCaja, MetodoPago, PagoFactura
)
from inventario.models import Producto, MovimientoInventario
from .forms import ClienteForm

logger = logging.getLogger('ventas')

# =============================================================================
# 🧰 UTILIDADES
# =============================================================================

D2 = Decimal('0.01')  # quantize target reutilizable

def decimal_to_float(value):
    """Convierte Decimal a float de forma segura."""
    try:
        return float(value) if value is not None else 0.0
    except (TypeError, ValueError):
        return 0.0

def float_to_decimal(value):
    """Convierte float/str a Decimal de forma segura."""
    try:
        return Decimal(str(value)).quantize(D2, rounding=ROUND_HALF_UP) if value is not None else Decimal('0.00')
    except (TypeError, ValueError, InvalidOperation):
        return Decimal('0.00')

def _serialize_cliente(cli):
    """Serializa un objeto Cliente a dict."""
    return {
        'id': cli.id,
        'tipo_documento': cli.tipo_documento,
        'documento': cli.documento,
        'nombre': cli.nombre,
        'apellido': cli.apellido,
        'telefono': cli.telefono,
        'email': cli.email,
        'nombre_completo': cli.nombre_completo,
    }

def _obtener_carrito(request):
    """Obtiene el carrito de la sesión."""
    return request.session.setdefault('carrito', [])

def _guardar_carrito(request, carrito):
    """Guarda el carrito en la sesión."""
    request.session['carrito'] = carrito
    request.session.modified = True

def _sesion_caja_activa(user):
    """Retorna la sesión de caja activa del usuario o None."""
    return (
        SesionCaja.objects
        .filter(cajero=user, fecha_cierre__isnull=True)
        .select_related('caja')
        .first()
    )

def _json_error(msg, status=400):
    return JsonResponse({'success': False, 'error': msg}, status=status)


# =============================================================================
# 🛒 VISTA PRINCIPAL DE FACTURACIÓN
# =============================================================================

@login_required
@cajero_required
@caja_abierta_required
def facturar_view(request):
    context = {
        'title': 'Facturación',
        'caja': request.sesion_caja.caja,
        'sesion': request.sesion_caja,
    }
    return render(request, 'ventas/facturar.html', context)


# =============================================================================
# 🔍 API: BÚSQUEDA DE PRODUCTOS
# =============================================================================

@ajax_login_required
@ajax_cajero_required
def buscar_productos_ajax(request):
    query = request.GET.get('q', '').strip()

    if len(query) < 2:
        return JsonResponse({'resultados': [], 'message': 'Ingrese al menos 2 caracteres'})

    try:
        productos = (
            Producto.objects
            .filter(
                Q(codigo_barra__icontains=query) | Q(descripcion__icontains=query),
                activo=True,
            )
            .select_related('categoria')[:20]
        )

        resultados = [
            {
                'id': p.id,
                'codigo_barra': p.codigo_barra,
                'descripcion': p.descripcion,
                'precio_venta': decimal_to_float(p.precio_venta),
                'impuesto_porcentaje': decimal_to_float(p.impuesto_porcentaje),
                'es_exento': p.es_exento,
                'stock_actual': p.stock_actual,
                'stock_minimo': p.stock_minimo,
                'categoria': str(p.categoria) if p.categoria else None,
            }
            for p in productos
        ]

        return JsonResponse({'success': True, 'resultados': resultados, 'count': len(resultados)})

    except Exception as e:
        logger.error('Error en buscar_productos_ajax: %s', e, exc_info=True)
        return _json_error(f'Error interno: {str(e)}', 500)


@login_required
@cajero_required
def detalle_producto_ajax(request, producto_id):
    try:
        p = Producto.objects.select_related('categoria').get(id=producto_id, activo=True)
        return JsonResponse({
            'success': True,
            'producto': {
                'id': p.id,
                'codigo_barra': p.codigo_barra,
                'descripcion': p.descripcion,
                'precio_venta': decimal_to_float(p.precio_venta),
                'costo': decimal_to_float(p.costo),
                'impuesto_porcentaje': decimal_to_float(p.impuesto_porcentaje),
                'es_exento': p.es_exento,
                'stock_actual': p.stock_actual,
                'margen_ganancia': decimal_to_float(p.margen_ganancia),
                'precio_con_impuesto': decimal_to_float(p.precio_con_impuesto),
            }
        })
    except Producto.DoesNotExist:
        return _json_error('Producto no encontrado', 404)


# =============================================================================
# 🛒 API: GESTIÓN DEL CARRITO
# =============================================================================

@login_required
@cajero_required
@require_http_methods(["POST"])
@transaction.atomic
def agregar_al_carrito_ajax(request):
    try:
        data = json.loads(request.body)
        producto_id = data.get('producto_id')
        cantidad = int(data.get('cantidad', 1))

        if cantidad < 1:
            return _json_error('Cantidad inválida')

        producto = Producto.objects.select_for_update().get(id=producto_id, activo=True)

        carrito = _obtener_carrito(request)
        existente = next((i for i in carrito if i['producto_id'] == producto_id), None)
        nueva_cantidad = (existente['cantidad'] if existente else 0) + cantidad

        if producto.stock_actual < nueva_cantidad:
            return _json_error(f'Stock insuficiente. Disponible: {producto.stock_actual}')

        if existente:
            existente['cantidad'] = nueva_cantidad
            existente['subtotal'] = round(nueva_cantidad * float(producto.precio_venta), 2)
        else:
            carrito.append({
                'producto_id': producto.id,
                'codigo_barra': producto.codigo_barra,
                'descripcion': producto.descripcion,
                'cantidad': cantidad,
                'precio_unitario': decimal_to_float(producto.precio_venta),
                'impuesto_porcentaje': decimal_to_float(producto.impuesto_porcentaje),
                'es_exento': producto.es_exento,
                'subtotal': round(cantidad * decimal_to_float(producto.precio_venta), 2),
            })

        _guardar_carrito(request, carrito)
        return JsonResponse({'success': True, 'carrito': carrito, 'total_items': len(carrito)})

    except Producto.DoesNotExist:
        return _json_error('Producto no encontrado', 404)
    except (json.JSONDecodeError, ValueError):
        return _json_error('Datos inválidos')
    except Exception as e:
        logger.error('Error agregando al carrito: %s', e)
        return _json_error('Error interno del servidor', 500)


@login_required
@cajero_required
@require_http_methods(["DELETE"])
def eliminar_del_carrito_ajax(request, item_id):
    try:
        carrito = _obtener_carrito(request)
        if not (0 <= item_id < len(carrito)):
            return _json_error('Item no encontrado', 404)
        carrito.pop(item_id)
        _guardar_carrito(request, carrito)
        return JsonResponse({'success': True, 'carrito': carrito})
    except Exception as e:
        logger.error('Error eliminando del carrito: %s', e)
        return _json_error('Error interno', 500)


@login_required
@cajero_required
@require_http_methods(["POST"])
def actualizar_carrito_ajax(request):
    try:
        data = json.loads(request.body)
        item_index = data.get('index')
        nueva_cantidad = int(data.get('cantidad', 1))

        if nueva_cantidad < 1:
            return _json_error('Cantidad mínima es 1')

        carrito = _obtener_carrito(request)
        if not (0 <= item_index < len(carrito)):
            return _json_error('Item no encontrado', 404)

        item = carrito[item_index]
        producto = Producto.objects.get(id=item['producto_id'], activo=True)

        if producto.stock_actual < nueva_cantidad:
            return _json_error(f'Stock insuficiente. Disponible: {producto.stock_actual}')

        item['cantidad'] = nueva_cantidad
        item['subtotal'] = round(nueva_cantidad * item['precio_unitario'], 2)
        _guardar_carrito(request, carrito)

        return JsonResponse({'success': True, 'carrito': carrito})

    except Exception as e:
        logger.error('Error actualizando carrito: %s', e)
        return _json_error('Error interno', 500)


@login_required
@cajero_required
@require_http_methods(["POST"])
def limpiar_carrito_ajax(request):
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
    try:
        data = json.loads(request.body)
        items = data.get('items', [])
        cliente_id = data.get('cliente_id')
        numero_control = data.get('numero_control')
        pagos_data = data.get('pagos', [])

        # ── Validaciones básicas ──────────────────────────────────────
        if not items:
            return _json_error('El carrito está vacío')
        if not pagos_data:
            return _json_error('Debes especificar al menos un método de pago')
        if not cliente_id:
            return _json_error('Debe seleccionar un cliente')

        sesion_caja = _sesion_caja_activa(request.user)
        if not sesion_caja:
            return _json_error('No tienes una sesión de caja abierta')

        # ── Validar stock y calcular totales ──────────────────────────
        productos_data = []
        total_base = Decimal('0.00')
        total_impuesto = Decimal('0.00')

        # Prefetch todos los productos de una sola query
        ids_productos = [item.get('producto_id') for item in items]
        productos_map = {
            p.id: p
            for p in Producto.objects.select_for_update().filter(id__in=ids_productos, activo=True)
        }

        for item in items:
            producto_id = item.get('producto_id')
            cantidad = int(item.get('cantidad', 1))
            producto = productos_map.get(producto_id)

            if not producto:
                return _json_error(f'Producto ID {producto_id} no encontrado', 404)
            if producto.stock_actual < cantidad:
                return _json_error(f'Stock insuficiente para: {producto.descripcion}')

            precio_unitario = float_to_decimal(item.get('precio_unitario', producto.precio_venta))
            subtotal = (Decimal(cantidad) * precio_unitario).quantize(D2, rounding=ROUND_HALF_UP)
            impuesto_linea = (
                Decimal('0.00') if producto.es_exento
                else (subtotal * producto.impuesto_porcentaje / Decimal('100')).quantize(D2, rounding=ROUND_HALF_UP)
            )

            productos_data.append({
                'producto': producto,
                'cantidad': cantidad,
                'precio_unitario': precio_unitario,
                'subtotal': subtotal,
                'impuesto': impuesto_linea,
                'impuesto_porcentaje': producto.impuesto_porcentaje,
                'es_exento': producto.es_exento,
            })
            total_base += subtotal
            total_impuesto += impuesto_linea

        monto_total = (total_base + total_impuesto).quantize(D2, rounding=ROUND_HALF_UP)

        # ── Validar que los pagos cubran el total ─────────────────────
        total_pagado = sum(float_to_decimal(p.get('monto_pagado', 0)) for p in pagos_data)
        if total_pagado < monto_total - Decimal('0.01'):
            return _json_error(
                f'El monto pagado (Bs. {total_pagado}) es menor al total (Bs. {monto_total})'
            )

        # ── Generar número de factura ─────────────────────────────────
        prefijo = f"C{sesion_caja.caja.numero_caja:02d}"
        ultima = (
            Factura.objects
            .filter(numero_factura__startswith=prefijo)
            .order_by('-numero_factura')
            .values_list('numero_factura', flat=True)
            .first()
        )
        siguiente = int(ultima.split('-')[1]) + 1 if ultima else 1
        numero_factura_str = f"{prefijo}-{siguiente:08d}"
        numero_control = numero_control or timezone.now().strftime('%Y%m%d%H%M%S')

        # ── Crear factura ─────────────────────────────────────────────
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
            fecha_impresion=timezone.now(),
        )

        # ── Crear detalles, actualizar inventario en bulk ─────────────
        detalles_bulk = []
        movimientos_bulk = []

        for pdata in productos_data:
            producto = pdata['producto']
            stock_anterior = producto.stock_actual
            producto.stock_actual -= pdata['cantidad']

            detalles_bulk.append(DetalleFactura(
                factura=factura,
                producto=producto,
                cantidad=pdata['cantidad'],
                precio_unitario=pdata['precio_unitario'],
                impuesto_porcentaje=pdata['impuesto_porcentaje'],
                es_exento=pdata['es_exento'],
                subtotal=pdata['subtotal'],
            ))
            movimientos_bulk.append(MovimientoInventario(
                producto=producto,
                empleado=request.user,
                tipo='SALIDA',
                cantidad=pdata['cantidad'],
                stock_anterior=stock_anterior,
                stock_nuevo=producto.stock_actual,
                referencia=factura.numero_factura,
            ))

        DetalleFactura.objects.bulk_create(detalles_bulk)
        # Actualizar stock individualmente (bulk_update no soporta select_for_update)
        for pdata in productos_data:
            pdata['producto'].save(update_fields=['stock_actual'])
        MovimientoInventario.objects.bulk_create(movimientos_bulk)

        # ── Crear pagos ───────────────────────────────────────────────
        metodos_ids = [p['metodo_pago_id'] for p in pagos_data]
        metodos_map = {m.id: m for m in MetodoPago.objects.filter(id__in=metodos_ids, activo=True)}

        pagos_bulk = []
        for pago in pagos_data:
            metodo = metodos_map.get(pago['metodo_pago_id'])
            if not metodo:
                logger.warning('Método de pago no encontrado: %s', pago.get('metodo_pago_id'))
                continue
            pagos_bulk.append(PagoFactura(
                factura=factura,
                metodo_pago=metodo,
                monto_pagado=float_to_decimal(pago['monto_pagado']),
                referencia_operacion=pago.get('referencia_operacion') or '',
                banco_emisor=pago.get('banco_emisor') or '',
                banco_receptor=pago.get('banco_receptor') or '',
                estado='PROCESADO',
            ))

        PagoFactura.objects.bulk_create(pagos_bulk)

        # ── Limpiar carrito ───────────────────────────────────────────
        request.session['carrito'] = []
        request.session.modified = True

        vuelto = (total_pagado - monto_total).quantize(D2, rounding=ROUND_HALF_UP)

        logger.info(
            '✅ Venta: %s | Total: %s | Pagado: %s | Vuelto: %s',
            factura.numero_factura, monto_total, total_pagado, vuelto
        )

        return JsonResponse({
            'success': True,
            'factura_id': factura.id,
            'numero_factura': factura.numero_factura,
            'monto_total': decimal_to_float(monto_total),
            'total_pagado': decimal_to_float(total_pagado),
            'vuelto': decimal_to_float(vuelto),
            'redirect': f'/ventas/factura/{factura.id}/ticket/',
        })

    except json.JSONDecodeError:
        return _json_error('Datos inválidos')
    except Exception as e:
        logger.error('Error crítico en procesar_factura_ajax: %s', e, exc_info=True)
        return _json_error(f'Error al procesar la venta: {str(e)[:100]}', 500)


# =============================================================================
# 👥 GESTIÓN DE CLIENTES
# =============================================================================

@login_required
@cajero_required
def lista_clientes_view(request):
    clientes = Cliente.objects.filter(activo=True).order_by('nombre')[:100]
    return render(request, 'ventas/clientes_list.html', {'clientes': clientes})


@ajax_login_required
@ajax_cajero_required
@require_http_methods(["GET"])
def buscar_cliente_ajax(request):
    query = request.GET.get('q', '').strip()

    if len(query) < 2:
        return JsonResponse({'clientes': []})

    try:
        clientes = (
            Cliente.objects
            .filter(
                Q(documento__icontains=query) |
                Q(nombre__icontains=query) |
                Q(apellido__icontains=query) |
                Q(telefono__icontains=query) |
                Q(email__icontains=query),
                activo=True,
            )
            .only('id', 'tipo_documento', 'documento', 'nombre', 'apellido', 'telefono', 'email')
            [:15]
        )

        return JsonResponse({
            'clientes': [_serialize_cliente(c) for c in clientes],
            'count': clientes.count(),
        })

    except Exception as e:
        logger.error('Error en buscar_cliente_ajax: %s', e, exc_info=True)
        return _json_error('Error al buscar clientes', 500)


@ajax_login_required
@ajax_cajero_required
@require_http_methods(["POST"])
def nuevo_cliente_view(request):
    try:
        form = ClienteForm(request.POST)
        if form.is_valid():
            cliente = form.save()
            return JsonResponse({
                'success': True,
                'message': 'Cliente registrado exitosamente',
                'cliente': _serialize_cliente(cliente),
            })

        errores = {field: errs[0] for field, errs in form.errors.items() if errs}
        return JsonResponse({'success': False, 'error': 'Datos inválidos', 'detalles': errores}, status=400)

    except Exception as e:
        logger.error('Error en nuevo_cliente_view: %s', e, exc_info=True)
        return _json_error(f'Error interno: {str(e)[:100]}', 500)


# =============================================================================
# 🧾 TICKET Y HISTORIAL
# =============================================================================

@login_required
@cajero_required
def ticket_factura_view(request, factura_id):
    factura = get_object_or_404(
        Factura.objects
        .select_related('cliente', 'caja', 'empleado')
        .prefetch_related('detalles__producto', 'pagos__metodo_pago'),
        id=factura_id,
    )

    if not request.user.es_administrador() and factura.empleado != request.user:
        return HttpResponse('Acceso denegado', status=403)

    context = {
        'factura': factura,
        'empresa': {
            'nombre': 'Mini Market C.A.',
            'rif': 'J-12345678-9',
            'direccion': 'Av. Principal, Local 1, Ciudad, Venezuela',
            'telefono': '+58 424-1234567',
            'correo': 'ventas@minimarket.com',
        },
        'para_impresion': True,
    }
    return render(request, 'ventas/tickets/factura_ticket.html', context)


# =============================================================================
# 🏪 GESTIÓN DE CAJA
# =============================================================================

@login_required
@cajero_required
def abrir_caja_view(request):
    if request.method == 'POST':
        caja_id = request.POST.get('caja_id')
        monto_inicial = request.POST.get('monto_inicial', 0)
        caja = get_object_or_404(Caja, id=caja_id, activa=True)

        if SesionCaja.objects.filter(cajero=request.user, fecha_cierre__isnull=True).exists():
            messages.error(request, 'Ya tienes una sesión de caja abierta.')
            return redirect('ventas:facturar')

        SesionCaja.objects.create(caja=caja, cajero=request.user, monto_inicial=monto_inicial)
        messages.success(request, f'✅ Caja #{caja.numero_caja} abierta exitosamente.')
        return redirect('ventas:facturar')

    cajas_disponibles = Caja.objects.filter(activa=True).exclude(
        id__in=SesionCaja.objects.filter(fecha_cierre__isnull=True).values('caja_id')
    )
    return render(request, 'ventas/abrir_caja.html', {'cajas': cajas_disponibles})


# =============================================================================
# 🔒 CERRAR CAJA
# =============================================================================

@login_required
@cajero_required
def cerrar_caja_view(request):
    sesion_caja = _sesion_caja_activa(request.user)

    if not sesion_caja:
        messages.error(request, 'No tienes una sesión de caja abierta.')
        return redirect('ventas:facturar')

    # ── Totales de la sesión ──────────────────────────────────────────
    base_filter = dict(
        caja=sesion_caja.caja,
        empleado=request.user,
        fecha_registro__gte=sesion_caja.fecha_apertura,
        estado='FACTURADA',
    )
    ventas_data = Factura.objects.filter(**base_filter).aggregate(
        total=Sum('monto_total'),
        cantidad=Count('id'),
    )

    total_ventas = ventas_data['total'] or Decimal('0.00')
    total_facturas = ventas_data['cantidad'] or 0
    monto_esperado = sesion_caja.monto_inicial + total_ventas

    ventas_por_metodo = (
        PagoFactura.objects
        .filter(
            factura__caja=sesion_caja.caja,
            factura__empleado=request.user,
            factura__fecha_registro__gte=sesion_caja.fecha_apertura,
            estado='PROCESADO',
        )
        .values('metodo_pago__nombre')
        .annotate(cantidad=Count('id'), total=Sum('monto_pagado'))
        .order_by('metodo_pago__nombre')
    )

    if request.method == 'POST':
        try:
            monto_final_real = Decimal(request.POST.get('monto_final_real', '0'))
            if monto_final_real < 0:
                messages.error(request, 'El monto real no puede ser negativo')
                return redirect('ventas:cerrar_caja')
        except InvalidOperation:
            messages.error(request, 'El monto ingresado no es válido')
            return redirect('ventas:cerrar_caja')

        observaciones = request.POST.get('observaciones', '')
        diferencia = monto_final_real - monto_esperado

        try:
            with transaction.atomic():
                sesion_caja.monto_final_real = monto_final_real
                sesion_caja.monto_final_esperado = monto_esperado
                sesion_caja.diferencia = diferencia
                sesion_caja.observaciones = observaciones
                sesion_caja.fecha_cierre = timezone.now()
                sesion_caja.save()

            logger.info(
                'Caja #%s cerrada por %s | Esperado: %s | Real: %s | Diferencia: %s',
                sesion_caja.caja.numero_caja, request.user.ficha,
                monto_esperado, monto_final_real, diferencia,
            )

            if diferencia > Decimal('0.01'):
                messages.success(request, f'✅ Caja cerrada. Sobrante: Bs. {diferencia:.2f}')
            elif diferencia < Decimal('-0.01'):
                messages.warning(request, f'⚠️ Caja cerrada. Faltante: Bs. {abs(diferencia):.2f}')
            else:
                messages.success(request, '✅ Caja cerrada. Todo cuadrado perfectamente ✨')

            return redirect('usuarios:dashboard')

        except Exception as e:
            logger.error('Error al cerrar caja: %s', e, exc_info=True)
            messages.error(request, f'Error al cerrar caja: {str(e)[:100]}')
            return redirect('ventas:cerrar_caja')

    context = {
        'sesion_caja': sesion_caja,
        'total_ventas': total_ventas,
        'total_facturas': total_facturas,
        'monto_esperado': monto_esperado,
        'ventas_por_metodo': ventas_por_metodo,
    }
    return render(request, 'ventas/cerrar_caja.html', context)


# =============================================================================
# 📡 API: ESTADO DE CAJA
# =============================================================================

@login_required
@cajero_required
def estado_caja_ajax(request):
    sesion = _sesion_caja_activa(request.user)
    if sesion:
        return JsonResponse({
            'abierta': True,
            'caja': {
                'id': sesion.caja.id,
                'numero': sesion.caja.numero_caja,
                'descripcion': sesion.caja.descripcion,
            },
            'apertura': sesion.fecha_apertura.isoformat(),
            'monto_inicial': decimal_to_float(sesion.monto_inicial),
        })
    return JsonResponse({'abierta': False})