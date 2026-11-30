
"""
URL configuration for sabor_andino project.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.shortcuts import redirect
from django.urls import include, path
from usuarios.views import perfil as perfil_view


def inicio(request):
    return redirect('login')


urlpatterns = [
    path('', inicio, name='inicio'),
    path('login/', auth_views.LoginView.as_view(), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('perfil/', perfil_view, name='perfil'),
    path('admin/', admin.site.urls),
    path('usuarios/', include('usuarios.urls')),
    path('acopio/', include('acopio.urls')),
    path('calidad/', include('calidad.urls')),
    path('produccion/', include('produccion.urls')),
    path('inventario/', include('inventario.urls')),
    path('catalogo/', include('catalogo.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
