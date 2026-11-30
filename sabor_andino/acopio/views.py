from django.contrib import messages
from django.db import transaction
from django.db.models import Prefetch
from django.shortcuts import redirect, render

from usuarios.decorators import roles_requeridos
from .forms import ComprobanteAcopioForm, MateriaPrimaForm, ProveedorForm
from .models import ComprobanteAcopio, DetalleAcopio, EstadoCalidad, MateriaPrima, Proveedor


@roles_requeridos('ACOPIADOR', 'SOCIO_GERENTE')
def acopio_dashboard(request):
    comprobantes = ComprobanteAcopio.objects.filter(
        is_active=True
    ).select_related('id_proveedor').prefetch_related(
        Prefetch(
            'detalles',
            queryset=DetalleAcopio.objects.filter(is_active=True).select_related('id_materia_prima'),
        )
    ).order_by('-fecha_emision', '-hora_emision')[:10]

    materias_primas = MateriaPrima.objects.filter(
        is_active=True
    ).select_related('id_proveedor')

    return render(request, 'acopio/acopio_dashboard.html', {
        'comprobantes': comprobantes,
        'materias_primas': materias_primas,
    })


@roles_requeridos('ACOPIADOR', 'SOCIO_GERENTE')
def crear_comprobante(request):
    if request.method == 'POST':
        form = ComprobanteAcopioForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                comprobante = form.save(commit=False)
                comprobante.kilos_netos = comprobante.kilos_brutos - comprobante.tara
                comprobante.save()

                materia_prima = MateriaPrima.objects.select_for_update().get(
                    pk=form.cleaned_data['materia_prima'].pk
                )

                DetalleAcopio.objects.create(
                    id_comprobante_acopio=comprobante,
                    id_materia_prima=materia_prima,
                    kilos_recibidos=comprobante.kilos_netos,
                    precio_unitario=form.cleaned_data['precio_unitario'],
                )

                materia_prima.stock_kilos += comprobante.kilos_netos
                materia_prima.estado_calidad = EstadoCalidad.PENDIENTE
                materia_prima.save(update_fields=['stock_kilos', 'estado_calidad'])

            messages.success(
                request,
                f'Comprobante ACO-{comprobante.id_comprobante_acopio:05d} guardado correctamente. '
                'Materia prima en estado Pendiente.',
            )
            return redirect('acopio:acopio_dashboard')
        else:
            messages.error(request, 'Error al registrar el comprobante. Verifique los datos.')
    else:
        form = ComprobanteAcopioForm()

    return render(request, 'acopio/carga_acopio.html', {'form': form})


@roles_requeridos('ACOPIADOR', 'SOCIO_GERENTE')
def lista_materias_primas(request):
    materias_primas = MateriaPrima.objects.filter(
        is_active=True
    ).select_related('id_proveedor')
    return render(request, 'acopio/materias_primas_lista.html', {'materias_primas': materias_primas})


@roles_requeridos('ACOPIADOR', 'SOCIO_GERENTE')
def crear_materia_prima(request):
    if request.method == 'POST':
        form = MateriaPrimaForm(request.POST)
        if form.is_valid():
            materia_prima = form.save(commit=False)
            materia_prima.estado_calidad = EstadoCalidad.PENDIENTE
            materia_prima.save()
            messages.success(
                request,
                f'Materia prima "{materia_prima.nombre}" registrada en estado Pendiente.',
            )
            return redirect('acopio:lista_materias_primas')
        else:
            messages.error(request, 'Error al registrar la materia prima.')
    else:
        form = MateriaPrimaForm()

    return render(request, 'acopio/materia_prima_form.html', {'form': form})


@roles_requeridos('ACOPIADOR', 'SOCIO_GERENTE')
def lista_proveedores(request):
    proveedores = Proveedor.objects.filter(is_active=True)
    return render(request, 'acopio/proveedores_lista.html', {'proveedores': proveedores})


@roles_requeridos('ACOPIADOR', 'SOCIO_GERENTE')
def crear_proveedor(request):
    if request.method == 'POST':
        form = ProveedorForm(request.POST)
        if form.is_valid():
            proveedor = form.save()
            messages.success(request, f'Proveedor "{proveedor.nombre}" registrado exitosamente.')
            return redirect('acopio:lista_proveedores')
        else:
            messages.error(request, 'Error al crear el proveedor.')
    else:
        form = ProveedorForm()

    return render(request, 'acopio/proveedor_form.html', {'form': form})
