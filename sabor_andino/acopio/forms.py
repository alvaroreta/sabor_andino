import re

from django import forms

from .models import ComprobanteAcopio, DetalleAcopio, MateriaPrima, Proveedor


class ProveedorForm(forms.ModelForm):
    class Meta:
        model = Proveedor
        fields = ['nombre', 'telefono', 'direccion', 'rubro']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre / Razón Social'}),
            'telefono': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Teléfono',
                'inputmode': 'numeric',
                'pattern': '[0-9]+',
                'title': 'Solo se permiten números',
                'oninput': "this.value = this.value.replace(/[^0-9]/g, '')",
            }),
            'direccion': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Dirección'}),
            'rubro': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Rubro'}),
        }

    def clean_telefono(self):
        telefono = self.cleaned_data.get('telefono')
        if telefono and not re.fullmatch(r'[0-9]+', telefono):
            raise forms.ValidationError('El teléfono solo puede contener números.')
        return telefono


class MateriaPrimaForm(forms.ModelForm):
    class Meta:
        model = MateriaPrima
        fields = ['nombre', 'descripcion']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Pimentón Dulce'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class ComprobanteAcopioForm(forms.ModelForm):
    materia_prima = forms.ModelChoiceField(
        queryset=MateriaPrima.objects.all(),
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Materia Prima Recibida'
    )
    precio_unitario = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        initial=0.00,
        min_value=0,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        label='Precio de compra por kg'
    )

    class Meta:
        model = ComprobanteAcopio
        fields = [
            'id_proveedor',
            'materia_prima',
            'kilos_brutos',
            'tara',
            'porcentaje_humedad',
            'precio_unitario',
        ]
        widgets = {
            'id_proveedor': forms.Select(attrs={'class': 'form-select'}),
            'kilos_brutos': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'tara': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'porcentaje_humedad': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['id_proveedor'].empty_label = 'Seleccione una opción'
        self.fields['id_proveedor'].queryset = Proveedor.objects.filter(is_active=True)
        self.fields['materia_prima'].empty_label = 'Seleccione una opción'
        self.fields['materia_prima'].queryset = MateriaPrima.objects.filter(is_active=True)

    def clean(self):
        cleaned_data = super().clean()
        kilos_brutos = cleaned_data.get('kilos_brutos')
        tara = cleaned_data.get('tara')

        if kilos_brutos is not None and kilos_brutos <= 0:
            self.add_error('kilos_brutos', 'Los kilos brutos deben ser mayores a 0.')

        if tara is not None and tara < 0:
            self.add_error('tara', 'La tara no puede ser negativa.')

        if kilos_brutos is not None and tara is not None and tara >= kilos_brutos:
            self.add_error('tara', 'La tara no puede ser mayor o igual que los kilos brutos.')

        return cleaned_data


class DetalleAcopioForm(forms.ModelForm):
    class Meta:
        model = DetalleAcopio
        fields = ['id_materia_prima', 'kilos_recibidos', 'precio_unitario']
        widgets = {
            'id_materia_prima': forms.Select(attrs={'class': 'form-select'}),
            'kilos_recibidos': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'precio_unitario': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['id_materia_prima'].empty_label = 'Seleccione una opción'
        self.fields['id_materia_prima'].queryset = MateriaPrima.objects.filter(is_active=True)
