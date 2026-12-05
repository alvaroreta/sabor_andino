
from django import forms
from django.db.models import Case, IntegerField, Value, When

from acopio.models import DetalleAcopio, EstadoCalidad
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

    id_detalle_acopio = forms.ModelChoiceField(
        queryset=DetalleAcopio.objects.none(),
        required=False,
        label='Ingreso de materia prima',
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
            'id_detalle_acopio',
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

        self.fields['id_detalle_acopio'].empty_label = 'Seleccione una opción'
        self.fields['id_producto'].empty_label = 'Seleccione una opción'
        self.fields['tipo_ajuste'].choices = [
            ('', 'Seleccione una opción'),
            *[choice for choice in self.fields['tipo_ajuste'].choices if choice[0]],
        ]
        self.fields['motivo'].choices = [
            ('', 'Seleccione una opción'),
            *[choice for choice in self.fields['motivo'].choices if choice[0]],
        ]

        self.fields['id_detalle_acopio'].queryset = (
            DetalleAcopio.objects.filter(
                is_active=True,
                id_materia_prima__is_active=True,
            ).select_related(
                'id_materia_prima',
                'id_comprobante_acopio',
            ).annotate(
                orden_estado=Case(
                    When(estado_calidad=EstadoCalidad.APTA, then=Value(0)),
                    default=Value(1),
                    output_field=IntegerField(),
                )
            ).order_by(
                'orden_estado',
                'id_materia_prima__nombre',
                'id_comprobante_acopio_id',
            )
        )
        self.fields['id_detalle_acopio'].label_from_instance = (
            lambda detalle: (
                f"{detalle.id_materia_prima.nombre} - "
                f"ACO-{detalle.id_comprobante_acopio.id_comprobante_acopio:05d} - "
                f"{detalle.kilos_disponibles} kg disponibles - "
                f"{detalle.get_estado_calidad_display()}"
            )
        )

        self.fields['id_producto'].queryset = (
            Producto.objects.filter(
                is_active=True,
                lote__is_active=True,
                lote__estado_calidad='LIBERADO'
            ).distinct()
        )

        if not self.is_bound:
            self.fields['tipo_elemento'].initial = 'MATERIA_PRIMA'

    def clean(self):
        cleaned_data = super().clean()

        tipo_elemento = cleaned_data.get('tipo_elemento')
        detalle = cleaned_data.get('id_detalle_acopio')
        producto = cleaned_data.get('id_producto')
        cantidad = cleaned_data.get('cantidad')

        if tipo_elemento == 'MATERIA_PRIMA':
            if not detalle:
                self.add_error(
                    'id_detalle_acopio',
                    'Seleccione un ingreso de materia prima.'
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
            if detalle:
                self.add_error(
                    'id_detalle_acopio',
                    'No debe seleccionar un ingreso de materia prima.'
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
