from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404, render, redirect
from django.utils import timezone
from django.views.decorators.http import require_POST
from acopio.models import ComprobanteAcopio, DetalleAcopio, EstadoCalidad, MateriaPrima
from catalogo.models import Producto
from produccion.models import Lote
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

##-- Función de edición de perfil
@login_required
def editar_perfil(request, user_id=None):
    ##-- Chequeo de tipo de usuario para 
    if user_id is None:
        usuario = request.user
        if request.user.rol == 'SOCIO_GERENTE':
            form_class = PerfilSocioPropioForm
        else:
            form_class = PerfilPropioForm
    else:
        if request.user.rol != 'SOCIO_GERENTE':
            return render(request, '403.html', status=403)
        usuario = get_object_or_404(Usuario, pk=user_id)
        if usuario.pk == request.user.pk:
            form_class = PerfilSocioPropioForm
        else:
            form_class = PerfilSocioForm

    if request.method == 'POST':
        form = form_class(request.POST, request.FILES, instance=usuario)
        if form.is_valid():
            usuario = form.save()
            if getattr(form, 'password_cambiada', False) and usuario.pk == request.user.pk:
                update_session_auth_hash(request, usuario)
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
@require_POST
def reactivar_usuario(request, user_id):
    usuario = get_object_or_404(Usuario, pk=user_id)

    if usuario.is_active:
        messages.info(request, 'El usuario ya estaba activo.')
        return redirect('usuarios:lista')

    usuario.is_active = True
    usuario.save(update_fields=['is_active'])
    messages.success(request, f'Usuario {usuario.email} reactivado correctamente.')
    return redirect('usuarios:lista')


@roles_requeridos('SOCIO_GERENTE')
def lista_usuarios(request):
    usuarios = Usuario.objects.order_by(
        '-is_active', 'last_name', 'first_name'
    )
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

##--Función de vista de panel general de información restringido a socio_gerente
@roles_requeridos('SOCIO_GERENTE')
def panel(request):
    ##--Define las variables a mostrar
    hoy = timezone.localdate()
    materias = MateriaPrima.objects.filter(is_active=True)
    productos = Producto.objects.filter(is_active=True)
    usuarios = Usuario.objects.filter(is_active=True)
    lotes = Lote.objects.filter(is_active=True)

    ##--Crea diccionario con consultas a la base de datos a partir de sumas y conteos a los registros existentes
    contexto = {
        'total_materias': materias.count(),
        'kilos_materia_prima': materias.aggregate(total=Sum('stock_kilos'))['total'] or 0,
        'materias_pendientes': DetalleAcopio.objects.filter(
            is_active=True,
            estado_calidad=EstadoCalidad.PENDIENTE,
        ).count(),
        'total_productos': productos.count(),
        'unidades_stock': productos.aggregate(total=Sum('stock_actual'))['total'] or 0,
        'productos_sin_stock': productos.filter(stock_actual=0).count(),
        'total_usuarios': usuarios.count(),
        'usuarios_por_rol': [
            {
                'label': dict(Usuario.Roles.choices).get(fila['rol'], fila['rol']),
                'total': fila['total'],
            }
            for fila in usuarios.values('rol').annotate(total=Count('id')).order_by('rol')
        ],
        'total_lotes': lotes.count(),
        'procesos_activos': lotes.exclude(
            etapa_proceso=Lote.EtapaProceso.FINALIZADO
        ).count(),
        'procesos_finalizados': lotes.filter(
            etapa_proceso=Lote.EtapaProceso.FINALIZADO
        ).count(),
        'lotes_por_liberar': lotes.filter(
            estado_calidad=Lote.EstadoCalidad.PENDIENTE,
            etapa_proceso=Lote.EtapaProceso.FINALIZADO,
        ).count(),
        'acopios_mes': ComprobanteAcopio.objects.filter(
            is_active=True,
            fecha_emision__year=hoy.year,
            fecha_emision__month=hoy.month,
        ).count(),
    }

    return render(request, 'usuarios/panel.html', contexto)