"""
URL configuration for sabor_andino project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.shortcuts import redirect
from django.urls import include, path, reverse
from usuarios.views import editar_perfil as editar_perfil_view, perfil as perfil_view


class LoginView(auth_views.LoginView):
    redirect_authenticated_user = True

    def get_success_url(self):
        if self.request.user.rol == 'SOCIO_GERENTE':
            return reverse('usuarios:panel')
        return super().get_success_url()


def inicio(request):
    return redirect('login')



urlpatterns = [
    path('', inicio, name='inicio'),
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('perfil/editar/', editar_perfil_view, name='editar_perfil'),
    path('perfil/', perfil_view, name='perfil'),
    path('admin/', admin.site.urls),
    path('usuarios/', include('usuarios.urls')),
    path('inventario/', include('inventario.urls')),
    path('acopio/', include('acopio.urls')),
    path('calidad/', include('calidad.urls')),
    path('produccion/', include('produccion.urls')),
    path('catalogo/', include('catalogo.urls')),
]+ static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler403 = 'sabor_andino.views.error_403'
