import re

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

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


class CambioPasswordPerfilMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password_nueva'] = forms.CharField(
            label='Nueva contraseña',
            required=False,
            widget=forms.PasswordInput(attrs={'class': 'form-control', 'autocomplete': 'new-password'}),
            help_text='Dejá estos campos vacíos si no querés cambiarla.',
        )
        self.fields['password_confirmacion'] = forms.CharField(
            label='Repetir nueva contraseña',
            required=False,
            widget=forms.PasswordInput(attrs={'class': 'form-control', 'autocomplete': 'new-password'}),
        )

    def clean(self):
        cleaned = super().clean()
        nueva = cleaned.get('password_nueva')
        confirmacion = cleaned.get('password_confirmacion')

        if nueva or confirmacion:
            if not nueva:
                self.add_error('password_nueva', 'Ingresá la nueva contraseña.')
            if not confirmacion:
                self.add_error('password_confirmacion', 'Repetí la nueva contraseña.')

            if nueva and confirmacion and nueva != confirmacion:
                self.add_error('password_confirmacion', 'Las contraseñas nuevas no coinciden.')

            if nueva:
                try:
                    validate_password(nueva, self.instance)
                except ValidationError as error:
                    self.add_error('password_nueva', error)

        return cleaned

    def save(self, commit=True):
        usuario = super().save(commit=False)
        nueva = self.cleaned_data.get('password_nueva')
        self.password_cambiada = bool(nueva)
        if nueva:
            usuario.set_password(nueva)
        if commit:
            usuario.save()
            self.save_m2m()
        return usuario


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


class PerfilPropioForm(CamposNumericosMixin, CambioPasswordPerfilMixin, forms.ModelForm):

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


class PerfilSocioPropioForm(CambioPasswordPerfilMixin, PerfilSocioForm):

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
