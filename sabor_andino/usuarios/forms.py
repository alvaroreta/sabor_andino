import re

from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import Usuario


ATRIBUTOS_NUMERICOS = {
    'inputmode': 'numeric',
    'pattern': '[0-9]+',
    'title': 'Solo se permiten números',
    'oninput': "this.value = this.value.replace(/[^0-9]/g, '')",
}


class CamposNumericosMixin:
    def clean_dni(self):
        dni = self.cleaned_data.get('dni')
        if dni and not re.fullmatch(r'[0-9]+', dni):
            raise forms.ValidationError('El DNI solo puede contener números.')
        return dni

    def clean_telefono(self):
        telefono = self.cleaned_data.get('telefono')
        if telefono and not re.fullmatch(r'[0-9]+', telefono):
            raise forms.ValidationError('El teléfono solo puede contener números.')
        return telefono


class FotoPerfilWidget(forms.ClearableFileInput):
    template_name = 'widgets/clearable_file_input.html'


class UsuarioForm(CamposNumericosMixin, UserCreationForm):

    class Meta:
        model = Usuario
        fields = ('first_name', 'last_name', 'email', 'dni', 'telefono',
                  'direccion', 'rol', 'foto_perfil')
        widgets = {
            'dni': forms.TextInput(attrs={**ATRIBUTOS_NUMERICOS}),
            'telefono': forms.TextInput(attrs={**ATRIBUTOS_NUMERICOS}),
            'foto_perfil': FotoPerfilWidget(),
        }


class PerfilPropioForm(CamposNumericosMixin, forms.ModelForm):

    class Meta:
        model = Usuario
        fields = ['email', 'telefono', 'direccion', 'foto_perfil']
        widgets = {
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'telefono': forms.TextInput(attrs={'class': 'form-control', **ATRIBUTOS_NUMERICOS}),
            'direccion': forms.TextInput(attrs={'class': 'form-control'}),
            'foto_perfil': FotoPerfilWidget(attrs={'class': 'form-control'}),
        }


class PerfilSocioForm(CamposNumericosMixin, forms.ModelForm):

    class Meta:
        model = Usuario
        fields = [
            'first_name',
            'last_name',
            'email',
            'dni',
            'telefono',
            'direccion',
            'foto_perfil',
            'rol',
        ]
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'dni': forms.TextInput(attrs={'class': 'form-control', **ATRIBUTOS_NUMERICOS}),
            'telefono': forms.TextInput(attrs={'class': 'form-control', **ATRIBUTOS_NUMERICOS}),
            'direccion': forms.TextInput(attrs={'class': 'form-control'}),
            'foto_perfil': FotoPerfilWidget(attrs={'class': 'form-control'}),
            'rol': forms.Select(attrs={'class': 'form-select'}),
        }


class PerfilSocioPropioForm(PerfilSocioForm):

    class Meta(PerfilSocioForm.Meta):
        fields = [
            'first_name',
            'last_name',
            'email',
            'dni',
            'telefono',
            'direccion',
            'foto_perfil',
        ]
