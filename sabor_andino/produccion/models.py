from decimal import Decimal
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models


class Lote(models.Model):
    class EstadoLote(models.TextChoices):
        PENDIENTE = 'PENDIENTE', 'Pendiente'
        EN_PROCESO = 'EN_PROCESO', 'En Proceso'
        LIBERADO = 'LIBERADO', 'Liberado'

    class EtapaProceso(models.TextChoices):
        SECADO = 'SECADO', 'Secado'
        ESTACIONADO = 'ESTACIONADO', 'Estacionado'
        MOLIENDA = 'MOLIENDA', 'Molienda'
        MEZCLADO = 'MEZCLADO', 'Mezclado'
        FRACCIONAMIENTO = 'FRACCIONAMIENTO', 'Fraccionamiento'
        ENVASADO_ETIQUETADO = 'ENVASADO_ETIQUETADO', 'Envasado y Etiquetado'

    class EtapaProceso(models.TextChoices):
        SECADO = 'SECADO', 'Secado'
        ESTACIONADO = 'ESTACIONADO', 'Estacionado'
        MOLIENDA = 'MOLIENDA', 'Molienda'
        MEZCLADO = 'MEZCLADO', 'Mezclado'
        FRACCIONAMIENTO = 'FRACCIONAMIENTO', 'Fraccionamiento'
        ENVASADO_ETIQUETADO = 'ENVASADO_ETIQUETADO', 'Envasado y Etiquetado'
        FINALIZADO = 'FINALIZADO', 'Finalizado'

    id_lote = models.AutoField(primary_key=True)
    is_active = models.BooleanField('Activo', default=True)
    id_producto = models.ForeignKey(
        'catalogo.Producto',
        on_delete=models.CASCADE,
        db_column='id_producto',
        null=True,
        blank=True,
    )
    fecha_elaboracion = models.DateField()
    hora_elaboracion = models.TimeField()
    cantidad_producto = models.DecimalField(
        'Cantidad',
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    estado_calidad = models.CharField(
        'Estado de calidad',
        max_length=10,
        choices=EstadoCalidad.choices,
        default=EstadoCalidad.PENDIENTE,
    )
    etapa_proceso = models.CharField(
        'Etapa de proceso',
        max_length=20,
        choices=EtapaProceso.choices,
        blank=True,
        default='',
    )
    Estado = models.CharField(
        max_length=20, choices=EstadoLote.choices, default=EstadoLote.PENDIENTE)
    Etapa_Proceso = models.CharField(
        max_length=20, choices=EtapaProceso.choices, blank=True, default='')
    is_active = models.BooleanField(default=True)

    def clean(self):
        if self.Estado == self.EstadoLote.EN_PROCESO and not self.Etapa_Proceso:
            raise ValidationError(
                {'Etapa_Proceso': 'Indicá la etapa si el lote está en proceso.'})
        if self.Estado != self.EstadoLote.EN_PROCESO:
            self.Etapa_Proceso = '' 

    @property
    def admite_consumos(self):
        return self.Estado == self.EstadoLote.PENDIENTE

    @property
    def admite_consumos(self):
        return (
            self.estado_calidad == self.EstadoCalidad.PENDIENTE
            and self.etapa_proceso != self.EtapaProceso.FINALIZADO
        )

    def __str__(self):
        producto = self.id_producto or 'Sin producto'
        return f"Lote #{self.id_lote} - {producto}"


class ConsumoInsumoLote(models.Model):
    id_consumo = models.AutoField(primary_key=True)
    id_lote = models.ForeignKey('Lote', on_delete=models.CASCADE, db_column='id_lote')
    id_materia_prima = models.ForeignKey(
        'acopio.MateriaPrima',
        on_delete=models.CASCADE,
        db_column='id_materia_prima',
    )
    cantidad_utilizada_kg = models.DecimalField(
        'Cantidad utilizada (kg)',
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )

    def __str__(self):
        return f"Consumo #{self.id_consumo} - Lote {self.id_lote_id}"
