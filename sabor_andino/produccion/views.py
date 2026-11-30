from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from usuarios.decorators import roles_requeridos
from . import services
from .forms import ConsumoInsumoLoteForm, ProduccionForm
from .models import ConsumoInsumoLote, Lote


@roles_requeridos('JEFA_PLANTA', 'SOCIO_GERENTE')
def crear_lote(request):
    if request.method == 'POST':
        form = ProduccionForm(request.POST, request.FILES)
        if form.is_valid():
            lote = form.save()
            return redirect('produccion:detalle_lote', id_lote=lote.pk)
    else:
        form = ProduccionForm()
    return render(request, 'Produccion/crear_lote.html', {'form': form})


@roles_requeridos('JEFA_PLANTA', 'SOCIO_GERENTE')
def lista_lotes(request):
    lotes = Lote.objects.filter(
        is_active=True
    ).select_related('id_producto').order_by('-fecha_elaboracion', '-hora_elaboracion')
    return render(request, 'Produccion/lista_lotes.html', {'lotes': lotes})


@roles_requeridos('JEFA_PLANTA', 'SOCIO_GERENTE')
def detalle_lote(request, id_lote):
    lote = get_object_or_404(Lote, pk=id_lote, is_active=True)

    if request.method == 'POST':
        form = ConsumoInsumoLoteForm(request.POST, lote=lote)
        if form.is_valid():
            try:
                services.registrar_consumo(
                    lote.pk,
                    form.cleaned_data['id_materia_prima'].pk,
                    form.cleaned_data['cantidad_utilizada_kg'],
                )
            except ValidationError as error:
                form.add_error(None, error)
            else:
                messages.success(request, 'Insumo agregado y stock actualizado.')
                return redirect('produccion:detalle_lote', id_lote=lote.pk)
    else:
        form = ConsumoInsumoLoteForm(lote=lote)

    consumos = ConsumoInsumoLote.objects.filter(
        id_lote=lote,
        is_active=True,
    ).select_related('id_materia_prima')

    return render(request, 'Produccion/detalle_lote.html', {
        'lote': lote,
        'consumos': consumos,
        'form': form,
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
