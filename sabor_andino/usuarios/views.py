from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, render, redirect
from django.views.decorators.http import require_POST
from .forms import PerfilPropioForm, PerfilSocioForm, PerfilSocioPropioForm, UsuarioForm
from .decorators import roles_requeridos
from .models import Usuario

##-- Crea función de vista de perfil del usuario, solo restringida a usuarios logueados
@login_required
def perfil(request):
    return render(request, 'usuarios/perfil.html', {
        'perfil_usuario': request.user,
        'es_propio': True,
    })


@login_required
def editar_perfil(request, user_id=None):
    if user_id is None:
        usuario = request.user
        if request.user.rol == 'SOCIO_GERENTE':
            form_class = PerfilSocioPropioForm
        else:
            form_class = PerfilPropioForm
    else:
        if request.user.rol != 'SOCIO_GERENTE':
            raise PermissionDenied
        usuario = get_object_or_404(Usuario, pk=user_id)
        if usuario.pk == request.user.pk:
            form_class = PerfilSocioPropioForm
        else:
            form_class = PerfilSocioForm

    if request.method == 'POST':
        form = form_class(request.POST, request.FILES, instance=usuario)
        if form.is_valid():
            form.save()
            messages.success(request, 'Perfil actualizado correctamente.')
            if user_id is None:
                return redirect('perfil')
            return redirect('usuarios:detalle', user_id=usuario.pk)
    else:
        form = form_class(instance=usuario)

    return render(request, 'usuarios/perfil_form.html', {
        'form': form,
        'perfil_usuario': usuario,
        'es_ajeno': user_id is not None,
        'perfil_limitado': form_class is PerfilPropioForm,
    })


##-- Crea vista de perfil de usuarios del sistema, restringido a SOCIO_GERENTE
@roles_requeridos('SOCIO_GERENTE')
def perfil_usuario(request, user_id):
    usuario = get_object_or_404(Usuario, pk=user_id)
    return render(request, 'usuarios/perfil.html', {
        'perfil_usuario': usuario,
        'es_propio': False,
    })


##-- Crea consulta a todos los usuarios activos del sistema (IS_ACTIVE == True)- Restringido a SOCIO_GERENTE
@roles_requeridos('SOCIO_GERENTE')
@require_POST
def eliminar_usuario(request, user_id):
    usuario = get_object_or_404(Usuario, pk=user_id)

    if usuario.pk == request.user.pk:
        messages.error(request, 'No podés eliminar tu propio usuario.')
        return redirect('usuarios:lista')

    if not usuario.is_active:
        messages.info(request, 'El usuario ya estaba inactivo.')
        return redirect('usuarios:lista')

    usuario.is_active = False
    usuario.save(update_fields=['is_active'])
    messages.success(request, f'Usuario {usuario.email} eliminado correctamente.')
    return redirect('usuarios:lista')


@roles_requeridos('SOCIO_GERENTE')
def lista_usuarios(request):
    usuarios = Usuario.objects.filter(is_active=True).order_by('last_name', 'first_name')
    return render(request, 'usuarios/usuarios_lista.html', {'usuarios': usuarios})

##-- Creación de función de creación de usuario - Restringido a SOCIO_GERENTE
@roles_requeridos('SOCIO_GERENTE')
def crear_usuario(request):
    if request.method == 'POST':
        form = UsuarioForm(request.POST, request.FILES)
        if form.is_valid():
            usuario = form.save()
            messages.success(request, f'Usuario {usuario.email} creado correctamente.')
            return redirect('usuarios:lista')
    else:
        form = UsuarioForm()

    return render(request, 'usuarios/usuario_form.html', {'form': form})
