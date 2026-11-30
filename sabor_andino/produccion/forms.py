from django import forms
from django.core.exceptions import ValidationError
from .models import Lote, ConsumoInsumoLote
from catalogo.models import Producto
from acopio.models import MateriaPrima, EstadoCalidad

class ProduccionForm(forms.ModelForm):
    class Meta:
        model = Lote
        fields = ['id_lote', 'id_producto', 'fecha_elaboracion', 'hora_elaboracion', 'cantidad_producto', 'Estado', 'Etapa_Proceso']
        widgets = {
            'fecha_elaboracion': forms.DateInput(attrs={'type': 'date'}),
            'hora_elaboracion': forms.TimeInput(attrs={'type': 'time'}),
            'cantidad_producto': forms.NumberInput(attrs={'step': '0.01'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['id_producto'].queryset = Producto.objects.filter(is_active=True)
        self.fields['id_producto'].empty_label = 'Seleccione un producto'
        self.fields['Etapa_Proceso'].choices = (
            [('', '- Seleccione una etapa -')] + list(Lote.EtapaProceso.choices))

class ConsumoInsumoLoteForm(forms.ModelForm):
    class Meta:
        model = ConsumoInsumoLote
        fields = ['id_materia_prima', 'cantidad_utilizada_kg']
        widgets = {
            'cantidad_utilizada_kg': forms.NumberInput(
                attrs={'step': '0.01', 'min': '0.01'}),
        }

    def __init__(self, *args, lote=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.lote = lote
        campo = self.fields['id_materia_prima']
        campo.queryset = MateriaPrima.objects.filter(
            estado_calidad=EstadoCalidad.APTA, stock_kilos__gt=0)
        # Muestra el stock disponible en el desplegable
        campo.label_from_instance = lambda mp: f"{mp.nombre} - {mp.stock_kilos} kg disponibles"

    def clean(self):
        cleaned = super().clean()
        if self.lote and not self.lote.admite_consumos:
            raise ValidationError('Solo se pueden agregar insumos a lotes PENDIENTES.')

        mp = cleaned.get('id_materia_prima')
        cantidad = cleaned.get('cantidad_utilizada_kg')
        if mp and cantidad and cantidad > mp.stock_kilos:
            self.add_error(
                'cantidad_utilizada_kg',
                f'Stock insuficiente: disponible {mp.stock_kilos} kg.')
        return cleaned
