
from django.urls import path

from . import views

urlpatterns = [
    path('', views.tablero_inventario, name='tablero_inventario'),
    path('historial/', views.lista_ajustes, name='lista_ajustes'),
    path('nuevo/', views.crear_ajuste, name='crear_ajuste'),
    path('consultar-stock/', views.consultar_stock, name='consultar_stock'),
    path(
        'producto/<int:producto_id>/desactivar/',
        views.desactivar_producto,
        name='desactivar_producto'
    ),
    path(
        'productos-desactivados/',
        views.productos_desactivados,
        name='productos_desactivados'
    ),
    path(
        'rechazados/',
        views.productos_rechazados,
        name='productos_rechazados'
    ),
    path(
        'producto/<int:producto_id>/reactivar/',
        views.reactivar_producto,
        name='reactivar_producto'
    ),
]
