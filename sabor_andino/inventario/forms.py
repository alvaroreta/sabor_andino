
from django import forms

from acopio.models import MateriaPrima
from catalogo.models import Producto
from .models import AjusteStock


class AjusteStockForm(forms.ModelForm):
    TIPO_ELEMENTO = [
        ('MATERIA_PRIMA', 'Materia prima'),
        ('PRODUCTO', 'Producto terminado'),
    ]

    tipo_elemento = forms.ChoiceField(
        choices=TIPO_ELEMENTO,
        label='Tipo de elemento',
        widget=forms.Select(attrs={'class': 'form-control'}),
    )

    id_materia_prima = forms.ModelChoiceField(
        queryset=MateriaPrima.objects.none(),
        required=False,
        label='Materia prima',
        widget=forms.Select(attrs={'class': 'form-control'}),
    )

    id_producto = forms.ModelChoiceField(
        queryset=Producto.objects.none(),
        required=False,
        label='Producto terminado',
        widget=forms.Select(attrs={'class': 'form-control'}),
    )

    class Meta:
        model = AjusteStock
        fields = [
            'tipo_elemento',
            'id_materia_prima',
            'id_producto',
            'tipo_ajuste',
            'cantidad',
            'motivo',
        ]
        labels = {
            'tipo_ajuste': 'Tipo de ajuste',
            'cantidad': 'Cantidad',
            'motivo': 'Motivo del ajuste',
        }
        widgets = {
            'tipo_ajuste': forms.Select(attrs={'class': 'form-control'}),
            'cantidad': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0.01',
                'step': '0.01',
            }),
            'motivo': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['id_materia_prima'].queryset = (
            MateriaPrima.objects.filter(
                is_active=True,
                estado_calidad__in=['PENDIENTE', 'APTA']
            )
        )

        self.fields['id_producto'].queryset = (
            Producto.objects.filter(
                is_active=True,
                lote__is_active=True,
                lote__planillacalidad__tipo_evaluacion='LOTE_PT',
                lote__planillacalidad__resultado='LIBERADO'
            ).distinct()
        )

        if not self.is_bound:
            self.fields['tipo_elemento'].initial = 'MATERIA_PRIMA'

    def clean(self):
        cleaned_data = super().clean()

        tipo_elemento = cleaned_data.get('tipo_elemento')
        materia_prima = cleaned_data.get('id_materia_prima')
        producto = cleaned_data.get('id_producto')
        cantidad = cleaned_data.get('cantidad')

        if tipo_elemento == 'MATERIA_PRIMA':
            if not materia_prima:
                self.add_error(
                    'id_materia_prima',
                    'Seleccione una materia prima.'
                )
            if producto:
                self.add_error(
                    'id_producto',
                    'No debe seleccionar un producto.'
                )

        elif tipo_elemento == 'PRODUCTO':
            if not producto:
                self.add_error(
                    'id_producto',
                    'Seleccione un producto.'
                )
            if materia_prima:
                self.add_error(
                    'id_materia_prima',
                    'No debe seleccionar una materia prima.'
                )

        if cantidad is not None and cantidad <= 0:
            self.add_error(
                'cantidad',
                'La cantidad debe ser mayor que cero.'
            )

        if tipo_elemento == 'PRODUCTO' and cantidad is not None:
            if cantidad != cantidad.to_integral_value():
                self.add_error(
                    'cantidad',
                    'La cantidad de productos debe ser un número entero.'
                )

        return cleaned_data
