
from django.contrib import messages
from django.db import transaction
from django.db.models import Q, Sum
from django.http import JsonResponse
from django.shortcuts import redirect, render

from usuarios.decorators import roles_requeridos
from acopio.models import DetalleAcopio, EstadoCalidad, MateriaPrima
from catalogo.models import Producto

from .forms import AjusteStockForm
from .models import AjusteStock
from django.views.decorators.http import require_POST


@roles_requeridos('ENC_DEPOSITO', 'SOCIO_GERENTE')
def tablero_inventario(request):
    materias_primas = MateriaPrima.objects.filter(
        is_active=True
    ).annotate(
        kg_pendiente=Sum(
            'detalles_acopio__kilos_disponibles',
            filter=Q(
                detalles_acopio__is_active=True,
                detalles_acopio__estado_calidad=EstadoCalidad.PENDIENTE,
            ),
        ),
        kg_apta=Sum(
            'detalles_acopio__kilos_disponibles',
            filter=Q(
                detalles_acopio__is_active=True,
                detalles_acopio__estado_calidad=EstadoCalidad.APTA,
            ),
        ),
        kg_rechazada=Sum(
            'detalles_acopio__kilos_disponibles',
            filter=Q(
                detalles_acopio__is_active=True,
                detalles_acopio__estado_calidad=EstadoCalidad.RECHAZADA,
            ),
        ),
    ).prefetch_related('detalles_acopio').order_by('nombre')

    resumen = DetalleAcopio.objects.filter(
        is_active=True,
        id_materia_prima__is_active=True,
    ).aggregate(
        pendiente=Sum(
            'kilos_disponibles',
            filter=Q(estado_calidad=EstadoCalidad.PENDIENTE),
        ),
        apta=Sum(
            'kilos_disponibles',
            filter=Q(estado_calidad=EstadoCalidad.APTA),
        ),
        rechazada=Sum(
            'kilos_disponibles',
            filter=Q(estado_calidad=EstadoCalidad.RECHAZADA),
        ),
    )

    productos = Producto.objects.filter(
        is_active=True,
        lote__is_active=True,
        lote__estado_calidad='LIBERADO'
    ).distinct().order_by('nombre')

    return render(
        request,
        'inventario/tablero.html',
        {
            'materias_primas': materias_primas,
            'resumen': resumen,
            'productos': productos,
        }
    )


@roles_requeridos('ENC_DEPOSITO', 'SOCIO_GERENTE')
def lista_ajustes(request):
    ajustes = AjusteStock.objects.filter(is_active=True).select_related(
        'id_usuario',
        'id_materia_prima',
        'id_detalle_acopio',
        'id_detalle_acopio__id_comprobante_acopio',
        'id_producto',
    ).order_by('-fecha')

    return render(
        request,
        'inventario/lista_ajustes.html',
        {'ajustes': ajustes}
    )


@roles_requeridos('ENC_DEPOSITO', 'SOCIO_GERENTE')
def crear_ajuste(request):
    if request.method == 'POST':
        form = AjusteStockForm(request.POST)

        if form.is_valid():
            with transaction.atomic():
                ajuste = form.save(commit=False)
                ajuste.id_usuario = request.user

                cantidad = ajuste.cantidad

                if form.cleaned_data['tipo_elemento'] == 'MATERIA_PRIMA':
                    detalle = DetalleAcopio.objects.select_for_update().get(
                        pk=form.cleaned_data['id_detalle_acopio'].pk
                    )
                    materia_prima = MateriaPrima.objects.select_for_update().get(
                        pk=detalle.id_materia_prima_id
                    )

                    if ajuste.tipo_ajuste == AjusteStock.TipoAjuste.ALTA:
                        detalle.kilos_disponibles += cantidad
                        materia_prima.stock_kilos += cantidad
                    else:
                        if detalle.kilos_disponibles < cantidad:
                            form.add_error(
                                'cantidad',
                                'No hay suficiente stock en el ingreso seleccionado.'
                            )
                            return render(request, 'inventario/crear_ajuste.html', {
                                'form': form,
                                'stock_actual': None,
                            })

                        if materia_prima.stock_kilos < cantidad:
                            form.add_error(
                                'cantidad',
                                'No hay suficiente stock total de materia prima.'
                            )
                            return render(request, 'inventario/crear_ajuste.html', {
                                'form': form,
                                'stock_actual': None,
                            })

                        detalle.kilos_disponibles -= cantidad
                        materia_prima.stock_kilos -= cantidad

                    detalle.save(update_fields=['kilos_disponibles'])
                    materia_prima.save(update_fields=['stock_kilos'])
                    ajuste.id_materia_prima = materia_prima
                    ajuste.id_detalle_acopio = detalle

                else:
                    producto = Producto.objects.select_for_update().get(
                        pk=ajuste.id_producto.pk
                    )

                    cantidad_entera = int(cantidad)

                    if ajuste.tipo_ajuste == AjusteStock.TipoAjuste.ALTA:
                        producto.stock_actual += cantidad_entera
                    else:
                        if producto.stock_actual < cantidad_entera:
                            form.add_error(
                                'cantidad',
                                'No hay suficiente stock del producto.'
                            )
                            return render(request, 'inventario/crear_ajuste.html', {
                                'form': form,
                                'stock_actual': None,
                            })

                        producto.stock_actual -= cantidad_entera

                    producto.save(update_fields=['stock_actual'])

                ajuste.save()

            messages.success(
                request,
                'El ajuste de stock se registró correctamente.'
            )
            return redirect('tablero_inventario')

    else:
        form = AjusteStockForm()

    return render(
        request,
        'inventario/crear_ajuste.html',
        {
            'form': form,
            'stock_actual': None,
        }
    )


@roles_requeridos('ENC_DEPOSITO', 'SOCIO_GERENTE')
def consultar_stock(request):
    tipo = request.GET.get('tipo')
    elemento_id = request.GET.get('id')

    if not elemento_id:
        return JsonResponse(
            {'error': 'Elemento no seleccionado'},
            status=400
        )

    if tipo == 'DETALLE_ACOPIO':
        detalle = DetalleAcopio.objects.select_related(
            'id_materia_prima'
        ).filter(
            pk=elemento_id,
            is_active=True,
        ).first()

        if detalle is None:
            return JsonResponse(
                {'error': 'Ingreso de materia prima no encontrado'},
                status=404
            )

        return JsonResponse({
            'stock': str(detalle.kilos_disponibles),
            'unidad': 'kg',
            'stock_total': str(detalle.id_materia_prima.stock_kilos),
            'estado': detalle.get_estado_calidad_display(),
        })

    if tipo == 'MATERIA_PRIMA':
        elemento = MateriaPrima.objects.filter(
            pk=elemento_id,
            is_active=True,
        ).first()

        if elemento is None:
            return JsonResponse(
                {'error': 'Materia prima no encontrada'},
                status=404
            )

        return JsonResponse({
            'stock': str(elemento.stock_kilos),
            'unidad': 'kg'
        })

    if tipo == 'PRODUCTO':
        elemento = Producto.objects.filter(
            pk=elemento_id,
            is_active=True,
            lote__is_active=True,
            lote__estado_calidad='LIBERADO'
        ).distinct().first()

        if elemento is None:
            return JsonResponse(
                {'error': 'Producto no encontrado'},
                status=404
            )

        return JsonResponse({
            'stock': elemento.stock_actual,
            'unidad': 'unidades'
        })

    return JsonResponse(
        {'error': 'Tipo de elemento inválido'},
        status=400
    )

@roles_requeridos('ENC_DEPOSITO', 'SOCIO_GERENTE')
@require_POST
def desactivar_producto(request, producto_id):
    producto = Producto.objects.filter(
        pk=producto_id,
        is_active=True
    ).first()

    if producto is None:
        messages.error(request, 'El producto no existe o ya está desactivado.')
        return redirect('tablero_inventario')

    producto.is_active = False
    producto.save(update_fields=['is_active'])

    messages.success(
        request,
        f'El producto "{producto.nombre}" fue desactivado correctamente.'
    )

    return redirect('tablero_inventario')


@roles_requeridos('ENC_DEPOSITO', 'SOCIO_GERENTE')
def productos_desactivados(request):
    productos = Producto.objects.filter(
        is_active=False
    ).order_by('nombre')

    return render(
        request,
        'inventario/productos_desactivados.html',
        {'productos': productos}
    )


@roles_requeridos('ENC_DEPOSITO', 'SOCIO_GERENTE')
def productos_rechazados(request):
    productos = Producto.objects.filter(
        is_active=True,
        lote__is_active=True,
        lote__estado_calidad='RECHAZADO',
    ).annotate(
        unidades_rechazadas=Sum(
            'lote__cantidad_producto',
            filter=Q(
                lote__is_active=True,
                lote__estado_calidad='RECHAZADO',
            ),
        ),
    ).distinct().order_by('nombre')

    return render(
        request,
        'inventario/productos_rechazados.html',
        {'productos': productos}
    )


@roles_requeridos('ENC_DEPOSITO', 'SOCIO_GERENTE')
@require_POST
def reactivar_producto(request, producto_id):
    producto = Producto.objects.filter(
        pk=producto_id,
        is_active=False
    ).first()

    if producto is None:
        messages.error(
            request,
            'El producto no existe o ya está activo.'
        )
        return redirect('productos_desactivados')

    producto.is_active = True
    producto.save(update_fields=['is_active'])

    messages.success(
        request,
        f'El producto "{producto.nombre}" fue reactivado correctamente.'
    )

    return redirect('productos_desactivados')
