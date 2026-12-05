from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from usuarios.decorators import roles_requeridos
from catalogo.models import Producto
from . import services
from .forms import ConsumoInsumoLoteForm, ProduccionForm, ProductoTerminadoForm
from .models import ConsumoInsumoLote, Lote


@roles_requeridos('JEFA_PLANTA', 'SOCIO_GERENTE')
def crear_lote(request):
    if request.method == 'POST':
        form = ProduccionForm(request.POST, request.FILES)
        if form.is_valid():
            lote = form.save()
            messages.success(request, f'Lote #{lote.pk} creado correctamente.')
            return redirect('produccion:detalle_lote', id_lote=lote.pk)
    else:
        form = ProduccionForm()
    return render(request, 'Produccion/crear_lote.html', {'form': form})


@roles_requeridos('JEFA_PLANTA', 'SOCIO_GERENTE')
def lista_lotes(request):
    consumos = ConsumoInsumoLote.objects.filter(
        is_active=True
    ).select_related('id_materia_prima')
    lotes = Lote.objects.filter(
        is_active=True
    ).select_related('id_producto').prefetch_related(
        Prefetch(
            'consumoinsumolote_set',
            queryset=consumos,
            to_attr='consumos_activos',
        )
    ).order_by('-fecha_elaboracion', '-hora_elaboracion')
    return render(request, 'Produccion/lista_lotes.html', {'lotes': lotes})


@roles_requeridos('JEFA_PLANTA', 'SOCIO_GERENTE')
def detalle_lote(request, id_lote):
    lote = get_object_or_404(Lote, pk=id_lote, is_active=True)
    accion = request.POST.get('accion')
    form = ConsumoInsumoLoteForm(lote=lote)
    producto_form = None
    consumos = ConsumoInsumoLote.objects.filter(
        id_lote=lote,
        is_active=True,
    ).select_related('id_materia_prima', 'id_detalle_acopio')
    tiene_consumos = consumos.exists()

    if request.method == 'POST' and accion == 'avanzar_etapa':
        try:
            services.avanzar_etapa(lote.pk)
        except ValidationError as error:
            messages.error(request, error.messages[0])
        else:
            messages.success(request, 'Etapa de producción actualizada.')
        return redirect('produccion:detalle_lote', id_lote=lote.pk)

    if request.method == 'POST' and accion == 'crear_producto':
        if lote.etapa_proceso != Lote.EtapaProceso.FINALIZADO or lote.id_producto_id:
            messages.error(request, 'El lote no está listo para crear el producto terminado.')
            return redirect('produccion:detalle_lote', id_lote=lote.pk)

        producto_form = ProductoTerminadoForm(request.POST)
        if producto_form.is_valid():
            datos = producto_form.cleaned_data
            producto = Producto.objects.filter(
                nombre=datos['nombre'],
                linea=datos['linea'],
                presentacion=datos['presentacion'],
                is_active=True,
            ).first()

            if producto is None:
                producto = Producto.objects.create(
                    nombre=datos['nombre'],
                    linea=datos['linea'],
                    presentacion=datos['presentacion'],
                    precio_lista_1=datos['precio_lista_1'],
                )

            lote.id_producto = producto
            lote.save(update_fields=['id_producto'])
            messages.success(request, 'Producto terminado creado y asignado al lote.')
            return redirect('produccion:detalle_lote', id_lote=lote.pk)

    elif request.method == 'POST':
        form = ConsumoInsumoLoteForm(request.POST, lote=lote)
        if form.is_valid():
            try:
                services.registrar_consumo(
                    lote.pk,
                    form.cleaned_data['id_detalle_acopio'].pk,
                    form.cleaned_data['cantidad_utilizada_kg'],
                )
            except ValidationError as error:
                form.add_error(None, error)
                messages.error(request, error.messages[0])
            else:
                messages.success(request, 'Insumo agregado y stock actualizado.')
                return redirect('produccion:detalle_lote', id_lote=lote.pk)

    if (
        lote.etapa_proceso == Lote.EtapaProceso.FINALIZADO
        and not lote.id_producto_id
        and producto_form is None
    ):
        producto_form = ProductoTerminadoForm()

    siguiente = services.siguiente_etapa(lote)
    siguiente_etapa = Lote.EtapaProceso(siguiente).label if siguiente else ''
    puede_agregar_insumo = (
        lote.admite_consumos
        and not lote.etapa_proceso
        and not tiene_consumos
    )
    puede_avanzar = lote.admite_consumos and tiene_consumos and bool(siguiente_etapa)
    puede_quitar_consumo = lote.admite_consumos and not lote.etapa_proceso

    return render(request, 'Produccion/detalle_lote.html', {
        'lote': lote,
        'consumos': consumos,
        'tiene_consumos': tiene_consumos,
        'puede_agregar_insumo': puede_agregar_insumo,
        'puede_avanzar': puede_avanzar,
        'puede_quitar_consumo': puede_quitar_consumo,
        'form': form,
        'producto_form': producto_form,
        'siguiente_etapa': siguiente_etapa,
    })


@roles_requeridos('JEFA_PLANTA', 'SOCIO_GERENTE')
@require_POST
def eliminar_consumo(request, id_consumo):
    consumo = get_object_or_404(ConsumoInsumoLote, pk=id_consumo, is_active=True)
    lote_id = consumo.id_lote_id

    try:
        services.anular_consumo(consumo.pk)
        messages.success(request, 'Insumo quitado y stock devuelto.')
    except ValidationError as error:
        messages.error(request, error.messages[0])

    return redirect('produccion:detalle_lote', id_lote=lote_id)
