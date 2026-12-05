from django.core.exceptions import ValidationError
from django.db import transaction

from acopio.models import DetalleAcopio, EstadoCalidad, MateriaPrima
from .models import ConsumoInsumoLote, Lote

ETAPAS = [
    Lote.EtapaProceso.SECADO,
    Lote.EtapaProceso.ESTACIONADO,
    Lote.EtapaProceso.MOLIENDA,
    Lote.EtapaProceso.MEZCLADO,
    Lote.EtapaProceso.FRACCIONAMIENTO,
    Lote.EtapaProceso.ENVASADO_ETIQUETADO,
    Lote.EtapaProceso.FINALIZADO,
]


def siguiente_etapa(lote):
    if lote.etapa_proceso == Lote.EtapaProceso.FINALIZADO:
        return None
    if not lote.etapa_proceso:
        return ETAPAS[0]
    if lote.etapa_proceso not in ETAPAS:
        return ETAPAS[0]
    indice = ETAPAS.index(lote.etapa_proceso)
    if indice + 1 >= len(ETAPAS):
        return None
    return ETAPAS[indice + 1]


@transaction.atomic
def avanzar_etapa(lote_id):
    lote = Lote.objects.select_for_update().get(pk=lote_id, is_active=True)
    if lote.estado_calidad != Lote.EstadoCalidad.PENDIENTE:
        raise ValidationError('No se puede avanzar un lote que ya fue evaluado por calidad.')

    if not ConsumoInsumoLote.objects.filter(
        id_lote=lote,
        is_active=True,
    ).exists():
        raise ValidationError(
            'Agregue al menos un insumo antes de avanzar el proceso.'
        )

    siguiente = siguiente_etapa(lote)
    if not siguiente:
        raise ValidationError('El lote ya está finalizado.')

    lote.etapa_proceso = siguiente
    lote.save(update_fields=['etapa_proceso'])
    return lote


@transaction.atomic
def registrar_consumo(lote_id, detalle_id, cantidad):
    lote = Lote.objects.select_for_update().get(pk=lote_id, is_active=True)
    if not lote.admite_consumos:
        raise ValidationError('Solo se pueden agregar insumos a lotes PENDIENTES.')

    if lote.etapa_proceso:
        raise ValidationError('El lote ya inició las etapas y no admite nuevos insumos.')

    if ConsumoInsumoLote.objects.filter(
        id_lote=lote,
        is_active=True,
    ).exists():
        raise ValidationError('El lote ya tiene una materia prima registrada.')

    detalle = DetalleAcopio.objects.select_for_update().get(
        pk=detalle_id,
        is_active=True,
    )
    if detalle.estado_calidad != EstadoCalidad.APTA:
        raise ValidationError('El ingreso de materia prima no está APTA.')

    mp = MateriaPrima.objects.select_for_update().get(
        pk=detalle.id_materia_prima_id,
        is_active=True,
    )

    if cantidad <= 0:
        raise ValidationError('La cantidad debe ser mayor a 0.')
    if cantidad > detalle.kilos_disponibles:
        raise ValidationError(
            f'Stock insuficiente en el ingreso: {detalle.kilos_disponibles} kg disponibles.'
        )
    if cantidad > mp.stock_kilos:
        raise ValidationError(f'Stock insuficiente: disponible {mp.stock_kilos} kg.')

    detalle.kilos_disponibles -= cantidad
    detalle.save(update_fields=['kilos_disponibles'])

    mp.stock_kilos -= cantidad
    mp.save(update_fields=['stock_kilos'])

    return ConsumoInsumoLote.objects.create(
        id_lote=lote,
        id_materia_prima=mp,
        id_detalle_acopio=detalle,
        cantidad_utilizada_kg=cantidad,
    )


@transaction.atomic
def anular_consumo(consumo_id):
    consumo = ConsumoInsumoLote.objects.select_for_update().select_related(
        'id_lote',
        'id_detalle_acopio',
    ).get(pk=consumo_id, is_active=True)

    if not consumo.id_lote.admite_consumos:
        raise ValidationError('No se pueden quitar insumos de un lote que ya no está PENDIENTE.')

    if consumo.id_lote.etapa_proceso:
        raise ValidationError('No se pueden quitar insumos después de iniciar las etapas.')

    if consumo.id_detalle_acopio_id:
        detalle = DetalleAcopio.objects.select_for_update().get(
            pk=consumo.id_detalle_acopio_id
        )
        detalle.kilos_disponibles += consumo.cantidad_utilizada_kg
        detalle.save(update_fields=['kilos_disponibles'])

    mp = MateriaPrima.objects.select_for_update().get(pk=consumo.id_materia_prima_id)
    mp.stock_kilos += consumo.cantidad_utilizada_kg
    mp.save(update_fields=['stock_kilos'])

    consumo.is_active = False
    consumo.save(update_fields=['is_active'])
