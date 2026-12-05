from decimal import Decimal

from django import forms
from django.core.exceptions import ValidationError

from acopio.models import DetalleAcopio, EstadoCalidad
from .models import ConsumoInsumoLote, Lote


class FotoLoteWidget(forms.ClearableFileInput):
    template_name = 'widgets/clearable_file_input.html'


class ProduccionForm(forms.ModelForm):
    class Meta:
        model = Lote
        fields = [
            'fecha_elaboracion',
            'hora_elaboracion',
        ]
        widgets = {
            'fecha_elaboracion': forms.DateInput(attrs={'type': 'date'}),
            'hora_elaboracion': forms.TimeInput(attrs={'type': 'time'}),
            'cantidad_producto': forms.NumberInput(attrs={'class': 'form-control', 'step': '1', 'min': '1'}),
        }


class FotografiaLoteForm(forms.ModelForm):
    class Meta:
        model = Lote
        fields = ['fotografia']
        widgets = {
            'fotografia': FotoLoteWidget(attrs={
                'class': 'form-control',
                'accept': 'image/*',
            }),
        }


class ConsumoInsumoLoteForm(forms.ModelForm):
    class Meta:
        model = ConsumoInsumoLote
        fields = ['id_detalle_acopio', 'cantidad_utilizada_kg']
        widgets = {
            'cantidad_utilizada_kg': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01'}),
        }

    def __init__(self, *args, lote=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.lote = lote
        campo = self.fields['id_detalle_acopio']
        campo.required = True
        campo.empty_label = 'Seleccione una opción'
        campo.queryset = DetalleAcopio.objects.filter(
            is_active=True,
            estado_calidad=EstadoCalidad.APTA,
            kilos_disponibles__gt=0,
        ).select_related('id_materia_prima', 'id_comprobante_acopio')
        campo.label_from_instance = lambda detalle: (
            f"{detalle.id_materia_prima.nombre} - "
            f"ACO-{detalle.id_comprobante_acopio.id_comprobante_acopio:05d} - "
            f"{detalle.kilos_disponibles} kg disponibles"
        )

    def clean(self):
        cleaned = super().clean()

        if self.lote and not self.lote.admite_consumos:
            raise ValidationError('Solo se pueden agregar insumos a lotes no finalizados.')

        detalle = cleaned.get('id_detalle_acopio')
        cantidad = cleaned.get('cantidad_utilizada_kg')

        if detalle and cantidad and cantidad > detalle.kilos_disponibles:
            self.add_error(
                'cantidad_utilizada_kg',
                f'Stock insuficiente en el ingreso: {detalle.kilos_disponibles} kg disponibles.',
            )

        return cleaned


class ProductoTerminadoForm(forms.Form):
    nombre = forms.CharField(
        max_length=100,
        label='Nombre del producto',
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    linea = forms.CharField(
        max_length=50,
        label='Línea',
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    presentacion = forms.CharField(
        max_length=30,
        label='Presentación',
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    precio_lista_1 = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal('0.00'),
        initial=Decimal('0.00'),
        label='Precio',
        disabled=True,
        help_text='El Socio Gerente actualizará el precio desde Catálogo.',
        widget=forms.NumberInput(
            attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0.00',
                'disabled': 'disabled',
            }
        ),
    )
