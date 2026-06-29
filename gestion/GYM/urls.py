# gym/urls.py
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth import views as auth_views
from GYM import views

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),
    
    # Autenticación
    path('', views.login_view, name='login'),
    path('registro/', views.registro_socio, name='registro'),
    path('logout/', views.logout_view, name='logout'),
    
    # Vistas principales
    path('panel/', views.panel_principal, name='panel_principal'),
    path('planes/', views.planes_entrenamiento, name='planes_entrenamiento'),
    path('pagos/', views.control_pagos, name='control_pagos'),
    path('reportes/', views.reportes, name='reportes'),
    
    # CRUD de Socios
    path('socios/', views.lista_socios, name='lista_socios'),
    path('socios/editar/<int:socio_id>/', views.editar_socio, name='editar_socio'),
    path('socios/eliminar/<int:socio_id>/', views.eliminar_socio, name='eliminar_socio'),
    path('socios/detalle/<int:socio_id>/', views.detalle_socio, name='detalle_socio'),
    
    # CRUD de Pagos
    path('pagos/editar/<int:pago_id>/', views.editar_pago, name='editar_pago'),
    path('pagos/eliminar/<int:pago_id>/', views.eliminar_pago, name='eliminar_pago'),
    path('pagos/confirmar/<int:pago_id>/', views.confirmar_pago, name='confirmar_pago'),
    
    # CRUD de Rutinas
    path('rutinas/editar/<int:rutina_id>/', views.editar_rutina, name='editar_rutina'),
    path('rutinas/eliminar/<int:rutina_id>/', views.eliminar_rutina, name='eliminar_rutina'),
    
    # Gestión de Planes (solo admin)
    path('planes/nuevo/', views.nuevo_plan, name='nuevo_plan'),
    path('planes/editar/<int:plan_id>/', views.editar_plan, name='editar_plan'),
    path('planes/eliminar/<int:plan_id>/', views.eliminar_plan, name='eliminar_plan'),
    
    # Reportes específicos
    path('reportes/pagos-pendientes/', views.reporte_pagos_pendientes, name='reporte_pagos_pendientes'),
    path('reportes/socios-activos/', views.reporte_socios_activos, name='reporte_socios_activos'),
    path('reportes/ingresos-mensuales/', views.reporte_ingresos_mensuales, name='reporte_ingresos_mensuales'),
    path('reportes/exportar-excel/', views.exportar_excel, name='exportar_excel'),
    path('reportes/exportar-pdf/', views.exportar_pdf, name='exportar_pdf'),
    
    # Perfil de usuario
    path('perfil/', views.mi_perfil, name='mi_perfil'),
    path('perfil/cambiar-password/', views.cambiar_password, name='cambiar_password'),
    
    # Gestión de archivos
    path('descargar/comprobante/<int:pago_id>/', views.descargar_comprobante, name='descargar_comprobante'),
    
    # Búsqueda y filtros
    path('buscar/socios/', views.buscar_socios, name='buscar_socios'),
    
    # API endpoints (para AJAX)
    path('api/ciudades/', views.api_ciudades, name='api_ciudades'),
    path('api/planes/', views.api_planes, name='api_planes'),
]

# Configuración para archivos multimedia en desarrollo
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)