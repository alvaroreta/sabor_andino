from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import Usuario


class UsuarioForm(UserCreationForm):

    class Meta:
        model = Usuario
        fields = ('first_name', 'last_name', 'email', 'dni', 'telefono',
                  'direccion', 'rol', 'foto_perfil')


class PerfilPropioForm(forms.ModelForm):

    class Meta:
        model = Usuario
        fields = ['email', 'telefono', 'direccion', 'foto_perfil']
        widgets = {
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'telefono': forms.TextInput(attrs={'class': 'form-control'}),
            'direccion': forms.TextInput(attrs={'class': 'form-control'}),
            'foto_perfil': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }


class PerfilSocioForm(forms.ModelForm):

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
            'dni': forms.TextInput(attrs={'class': 'form-control'}),
            'telefono': forms.TextInput(attrs={'class': 'form-control'}),
            'direccion': forms.TextInput(attrs={'class': 'form-control'}),
            'foto_perfil': forms.ClearableFileInput(attrs={'class': 'form-control'}),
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
