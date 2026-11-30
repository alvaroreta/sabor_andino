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

    id_lote = models.AutoField(primary_key=True)
    id_producto = models.ForeignKey('catalogo.Producto',
        on_delete=models.CASCADE, db_column='id_producto')
    fecha_elaboracion = models.DateField()
    hora_elaboracion = models.TimeField()
    cantidad_producto = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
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

    def __str__(self):
        return f"Lote #{self.id_lote}"


class ConsumoInsumoLote(models.Model):
    id_consumo = models.AutoField(primary_key=True)
    id_lote = models.ForeignKey('Lote', on_delete=models.CASCADE, db_column='id_lote')
    id_materia_prima = models.ForeignKey(
        'acopio.MateriaPrima', on_delete=models.CASCADE, db_column='id_materia_prima')
    cantidad_utilizada_kg = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    is_active = models.BooleanField(default=True)