
from django.contrib import messages
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import redirect, render

from usuarios.decorators import roles_requeridos
from acopio.models import MateriaPrima
from catalogo.models import Producto

from .forms import AjusteStockForm
from .models import AjusteStock


@roles_requeridos('ENC_DEPOSITO', 'SOCIO_GERENTE')
def tablero_inventario(request):
    materias_primas = MateriaPrima.objects.filter(
        is_active=True
    ).select_related('id_proveedor').order_by('nombre')

    productos = Producto.objects.filter(
        is_active=True
    ).order_by('nombre')

    return render(
        request,
        'inventario/tablero.html',
        {
            'materias_primas': materias_primas,
            'productos': productos,
        }
    )


@roles_requeridos('ENC_DEPOSITO', 'SOCIO_GERENTE')
def lista_ajustes(request):
    ajustes = AjusteStock.objects.filter(is_active=True).select_related(
        'id_usuario',
        'id_materia_prima',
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
                    materia_prima = MateriaPrima.objects.select_for_update().get(
                        pk=ajuste.id_materia_prima.pk
                    )

                    if ajuste.tipo_ajuste == AjusteStock.TipoAjuste.ALTA:
                        materia_prima.stock_kilos += cantidad
                    else:
                        if materia_prima.stock_kilos < cantidad:
                            form.add_error(
                                'cantidad',
                                'No hay suficiente stock de materia prima.'
                            )
                            return render(request, 'inventario/crear_ajuste.html', {
                                'form': form,
                                'stock_actual': None,
                            })

                        materia_prima.stock_kilos -= cantidad

                    materia_prima.save(update_fields=['stock_kilos'])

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

    if tipo == 'MATERIA_PRIMA':
        elemento = MateriaPrima.objects.filter(
            pk=elemento_id,
            is_active=True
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
            is_active=True
        ).first()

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
