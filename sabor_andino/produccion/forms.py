from decimal import Decimal

from django import forms
from django.core.exceptions import ValidationError

from acopio.models import EstadoCalidad, MateriaPrima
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
        fields = ['id_materia_prima', 'cantidad_utilizada_kg']
        widgets = {
            'cantidad_utilizada_kg': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01'}),
        }

    def __init__(self, *args, lote=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.lote = lote
        campo = self.fields['id_materia_prima']
        campo.queryset = MateriaPrima.objects.filter(
            is_active=True,
            estado_calidad=EstadoCalidad.APTA,
            stock_kilos__gt=0,
        )
        campo.label_from_instance = lambda mp: f"{mp.nombre} - {mp.stock_kilos} kg disponibles"

    def clean(self):
        cleaned = super().clean()

        if self.lote and not self.lote.admite_consumos:
            raise ValidationError('Solo se pueden agregar insumos a lotes no finalizados.')

        mp = cleaned.get('id_materia_prima')
        cantidad = cleaned.get('cantidad_utilizada_kg')

        if mp and cantidad and cantidad > mp.stock_kilos:
            self.add_error(
                'cantidad_utilizada_kg',
                f'Stock insuficiente: disponible {mp.stock_kilos} kg.',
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
        min_value=Decimal('0.01'),
        label='Precio lista 1',
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01'}),
    )
