
from django.urls import path

from . import views

urlpatterns = [
    path('', views.tablero_inventario, name='tablero_inventario'),
    path('historial/', views.lista_ajustes, name='lista_ajustes'),
    path('nuevo/', views.crear_ajuste, name='crear_ajuste'),
    path('consultar-stock/', views.consultar_stock, name='consultar_stock'),
]
