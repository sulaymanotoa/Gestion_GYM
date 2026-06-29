# core/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Sum, Count, Q
from datetime import datetime, timedelta, date
from .models import Socio, Pago, PlanEntrenamiento, RutinaEjercicio, CiudadEcuador
from .forms import RegistroSocioForm, PagoForm, RutinaForm
from django.contrib.auth.models import User

def registro_socio(request):
    if request.method == 'POST':
        form = RegistroSocioForm(request.POST)
        if form.is_valid():
            # Crear usuario
            user = User.objects.create_user(
                username=form.cleaned_data['cedula'],
                password=form.cleaned_data['password'],
                first_name=form.cleaned_data['nombres'],
                last_name=form.cleaned_data['apellidos'],
                email=f"{form.cleaned_data['cedula']}@gymecuador.com"
            )
            
            # Crear socio
            socio = form.save(commit=False)
            socio.usuario = user
            socio.save()
            
            messages.success(request, f'¡Socio {socio.nombres} registrado exitosamente!')
            return redirect('login')
    else:
        form = RegistroSocioForm()
    
    ciudades = CiudadEcuador.objects.all()
    return render(request, 'registro_socios.html', {'form': form, 'ciudades': ciudades})

def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            messages.success(request, f'¡Bienvenido {user.first_name}!')
            return redirect('panel_principal')
        else:
            messages.error(request, 'Credenciales inválidas')
    
    return render(request, 'login.html')

@login_required
def logout_view(request):
    logout(request)
    messages.info(request, 'Sesión cerrada exitosamente')
    return redirect('login')

@login_required
def panel_principal(request):
    hoy = date.today()
    socios_activos = Socio.objects.filter(activo=True).count()
    pagos_mes = Pago.objects.filter(fecha_pago__year=hoy.year, fecha_pago__month=hoy.month).aggregate(
        total=Sum('monto'))['total'] or 0
    
    pagos_vencidos = Pago.objects.filter(fecha_vencimiento__lt=hoy, confirmado=False).count()
    
    context = {
        'socios_activos': socios_activos,
        'pagos_mes': pagos_mes,
        'pagos_vencidos': pagos_vencidos,
        'fecha_actual': hoy,
    }
    return render(request, 'panel_principal.html', context)

@login_required
def planes_entrenamiento(request):
    planes = PlanEntrenamiento.objects.all()
    socio = request.user.socio if hasattr(request.user, 'socio') else None
    rutinas = RutinaEjercicio.objects.filter(socio=socio) if socio else []
    
    if request.method == 'POST' and 'cambiar_plan' in request.POST:
        plan_id = request.POST.get('plan_id')
        nuevo_plan = get_object_or_404(PlanEntrenamiento, id=plan_id)
        socio.plan_actual = nuevo_plan
        socio.save()
        messages.success(request, f'Plan cambiado a {nuevo_plan.get_nombre_display()}')
        return redirect('planes_entrenamiento')
    
    if request.method == 'POST' and 'agregar_rutina' in request.POST:
        form = RutinaForm(request.POST)
        if form.is_valid():
            rutina = form.save(commit=False)
            rutina.socio = socio
            rutina.save()
            messages.success(request, 'Ejercicio agregado a la rutina')
            return redirect('planes_entrenamiento')
    
    form_rutina = RutinaForm()
    return render(request, 'planes_entrenamiento.html', {
        'planes': planes,
        'socio': socio,
        'rutinas': rutinas,
        'form_rutina': form_rutina,
    })

@login_required
def control_pagos(request):
    socio = request.user.socio if hasattr(request.user, 'socio') else None
    pagos = Pago.objects.filter(socio=socio).order_by('-fecha_pago')
    
    if request.method == 'POST':
        form = PagoForm(request.POST, request.FILES)
        if form.is_valid():
            pago = form.save(commit=False)
            pago.socio = socio
            pago.monto = socio.plan_actual.precio_mensual if socio.plan_actual else 25
            pago.save()
            messages.success(request, f'Pago de ${pago.monto} registrado exitosamente')
            return redirect('control_pagos')
    else:
        form = PagoForm()
    
    # Calcular estado de pagos
    pagos_pendientes = []
    if socio and socio.plan_actual:
        ultimo_pago = pagos.filter(confirmado=True).first()
        if ultimo_pago and ultimo_pago.fecha_vencimiento < date.today():
            pagos_pendientes.append(ultimo_pago)
    
    return render(request, 'control_pagos.html', {
        'form': form,
        'pagos': pagos,
        'socio': socio,
        'pagos_pendientes': pagos_pendientes,
    })

@login_required
@user_passes_test(lambda u: u.is_staff)
def reportes(request):
    # Reporte de socios por ciudad
    socios_por_ciudad = Socio.objects.values('ciudad__nombre').annotate(total=Count('id'))
    
    # Reporte de ingresos mensuales
    ingresos_mensuales = Pago.objects.filter(confirmado=True).values('fecha_pago__year', 'fecha_pago__month').annotate(
        total=Sum('monto')).order_by('-fecha_pago__year', '-fecha_pago__month')[:6]
    
    # Reporte de planes más populares
    planes_populares = PlanEntrenamiento.objects.annotate(
        num_socios=Count('socio')).order_by('-num_socios')
    
    # Socios morosos (pagos vencidos)
    hoy = date.today()
    socios_morosos = Socio.objects.filter(
        pagos__fecha_vencimiento__lt=hoy,
        pagos__confirmado=False,
        activo=True
    ).distinct()
    
    context = {
        'socios_por_ciudad': socios_por_ciudad,
        'ingresos_mensuales': ingresos_mensuales,
        'planes_populares': planes_populares,
        'socios_morosos': socios_morosos,
    }
    return render(request, 'reportes.html', context)
from django.http import JsonResponse, HttpResponse, FileResponse
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Q
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
import pandas as pd
import io

@login_required
def lista_socios(request):
    """Lista todos los socios con paginación y búsqueda"""
    socios = Socio.objects.filter(activo=True).order_by('-fecha_registro')
    
    # Búsqueda
    query = request.GET.get('q')
    if query:
        socios = socios.filter(
            Q(nombres__icontains=query) |
            Q(apellidos__icontains=query) |
            Q(cedula__icontains=query)
        )
    
    paginator = Paginator(socios, 10)
    page = request.GET.get('page')
    socios_page = paginator.get_page(page)
    
    return render(request, 'lista_socios.html', {'socios': socios_page, 'query': query})

@login_required
def editar_socio(request, socio_id):
    """Editar información del socio"""
    socio = get_object_or_404(Socio, id=socio_id)
    
    # Verificar permisos (solo el propio socio o admin)
    if request.user != socio.usuario and not request.user.is_staff:
        messages.error(request, 'No tienes permiso para editar este socio')
        return redirect('panel_principal')
    
    if request.method == 'POST':
        form = RegistroSocioForm(request.POST, instance=socio)
        if form.is_valid():
            form.save()
            messages.success(request, f'Socio {socio.nombres} actualizado exitosamente')
            return redirect('detalle_socio', socio_id=socio.id)
    else:
        form = RegistroSocioForm(instance=socio)
    
    return render(request, 'editar_socio.html', {'form': form, 'socio': socio})

@login_required
@user_passes_test(lambda u: u.is_staff)
def eliminar_socio(request, socio_id):
    """Eliminar socio (soft delete o hard delete)"""
    socio = get_object_or_404(Socio, id=socio_id)
    
    if request.method == 'POST':
        # Cambiar a inactivo en lugar de eliminar
        socio.activo = False
        socio.save()
        socio.usuario.is_active = False
        socio.usuario.save()
        
        messages.success(request, f'Socio {socio.nombres} ha sido dado de baja')
        return redirect('lista_socios')
    
    return render(request, 'confirmar_eliminar.html', {'socio': socio})

@login_required
def detalle_socio(request, socio_id):
    """Ver detalle completo del socio"""
    socio = get_object_or_404(Socio, id=socio_id)
    pagos = Pago.objects.filter(socio=socio).order_by('-fecha_pago')[:10]
    rutinas = RutinaEjercicio.objects.filter(socio=socio)
    
    # Calcular estado de pagos
    ultimo_pago = pagos.first() if pagos else None
    estado_pago = "No registra pagos"
    if ultimo_pago:
        if ultimo_pago.fecha_vencimiento < date.today() and not ultimo_pago.confirmado:
            estado_pago = "Moroso"
        elif not ultimo_pago.confirmado:
            estado_pago = "Pendiente"
        else:
            estado_pago = "Al día"
    
    return render(request, 'detalle_socio.html', {
        'socio': socio,
        'pagos': pagos,
        'rutinas': rutinas,
        'estado_pago': estado_pago,
    })

@login_required
def editar_pago(request, pago_id):
    """Editar información de un pago"""
    pago = get_object_or_404(Pago, id=pago_id)
    socio = pago.socio
    
    if request.user != socio.usuario and not request.user.is_staff:
        messages.error(request, 'No tienes permiso para editar este pago')
        return redirect('control_pagos')
    
    if request.method == 'POST':
        form = PagoForm(request.POST, request.FILES, instance=pago)
        if form.is_valid():
            form.save()
            messages.success(request, 'Pago actualizado exitosamente')
            return redirect('control_pagos')
    else:
        form = PagoForm(instance=pago)
    
    return render(request, 'editar_pago.html', {'form': form, 'pago': pago})

@login_required
def eliminar_pago(request, pago_id):
    """Eliminar un registro de pago"""
    pago = get_object_or_404(Pago, id=pago_id)
    
    if request.user != pago.socio.usuario and not request.user.is_staff:
        messages.error(request, 'No tienes permiso para eliminar este pago')
        return redirect('control_pagos')
    
    if request.method == 'POST':
        pago.delete()
        messages.success(request, 'Pago eliminado exitosamente')
        return redirect('control_pagos')
    
    return render(request, 'confirmar_eliminar_pago.html', {'pago': pago})

@login_required
def confirmar_pago(request, pago_id):
    """Confirmar pago por parte del administrador"""
    if not request.user.is_staff:
        messages.error(request, 'Solo administradores pueden confirmar pagos')
        return redirect('control_pagos')
    
    pago = get_object_or_404(Pago, id=pago_id)
    pago.confirmado = True
    pago.save()
    
    messages.success(request, f'Pago de {pago.socio.nombres} confirmado exitosamente')
    return redirect('control_pagos')

@login_required
def editar_rutina(request, rutina_id):
    """Editar ejercicio de la rutina"""
    rutina = get_object_or_404(RutinaEjercicio, id=rutina_id)
    
    if request.user != rutina.socio.usuario and not request.user.is_staff:
        messages.error(request, 'No tienes permiso')
        return redirect('planes_entrenamiento')
    
    if request.method == 'POST':
        form = RutinaForm(request.POST, instance=rutina)
        if form.is_valid():
            form.save()
            messages.success(request, 'Rutina actualizada')
            return redirect('planes_entrenamiento')
    else:
        form = RutinaForm(instance=rutina)
    
    return render(request, 'editar_rutina.html', {'form': form, 'rutina': rutina})

@login_required
def eliminar_rutina(request, rutina_id):
    """Eliminar ejercicio de la rutina"""
    rutina = get_object_or_404(RutinaEjercicio, id=rutina_id)
    
    if request.method == 'POST':
        rutina.delete()
        messages.success(request, 'Ejercicio eliminado de la rutina')
        return redirect('planes_entrenamiento')
    
    return render(request, 'confirmar_eliminar_rutina.html', {'rutina': rutina})

@staff_member_required
def nuevo_plan(request):
    """Crear nuevo plan de entrenamiento (solo admin)"""
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        precio = request.POST.get('precio')
        descripcion = request.POST.get('descripcion')
        duracion = request.POST.get('duracion')
        
        plan = PlanEntrenamiento.objects.create(
            nombre=nombre,
            precio_mensual=precio,
            descripcion=descripcion,
            duracion_meses=duracion
        )
        messages.success(request, f'Plan {plan.nombre} creado exitosamente')
        return redirect('planes_entrenamiento')
    
    return render(request, 'nuevo_plan.html')

@staff_member_required
def editar_plan(request, plan_id):
    """Editar plan existente"""
    plan = get_object_or_404(PlanEntrenamiento, id=plan_id)
    
    if request.method == 'POST':
        plan.nombre = request.POST.get('nombre')
        plan.precio_mensual = request.POST.get('precio')
        plan.descripcion = request.POST.get('descripcion')
        plan.duracion_meses = request.POST.get('duracion')
        plan.save()
        messages.success(request, 'Plan actualizado')
        return redirect('planes_entrenamiento')
    
    return render(request, 'editar_plan.html', {'plan': plan})

@staff_member_required
def eliminar_plan(request, plan_id):
    """Eliminar plan (solo si no tiene socios asignados)"""
    plan = get_object_or_404(PlanEntrenamiento, id=plan_id)
    
    if plan.socio_set.exists():
        messages.error(request, 'No se puede eliminar un plan con socios asignados')
        return redirect('planes_entrenamiento')
    
    if request.method == 'POST':
        plan.delete()
        messages.success(request, 'Plan eliminado')
        return redirect('planes_entrenamiento')
    
    return render(request, 'confirmar_eliminar_plan.html', {'plan': plan})

@login_required
def mi_perfil(request):
    """Ver y editar perfil personal"""
    socio = request.user.socio
    
    if request.method == 'POST':
        socio.telefono = request.POST.get('telefono')
        socio.direccion = request.POST.get('direccion')
        socio.save()
        messages.success(request, 'Perfil actualizado exitosamente')
        return redirect('mi_perfil')
    
    return render(request, 'perfil.html', {'socio': socio})

@login_required
def cambiar_password(request):
    """Cambiar contraseña del usuario"""
    if request.method == 'POST':
        password_actual = request.POST.get('password_actual')
        nueva_password = request.POST.get('nueva_password')
        confirmar_password = request.POST.get('confirmar_password')
        
        if request.user.check_password(password_actual):
            if nueva_password == confirmar_password:
                request.user.set_password(nueva_password)
                request.user.save()
                messages.success(request, 'Contraseña cambiada exitosamente')
                return redirect('login')
            else:
                messages.error(request, 'Las contraseñas no coinciden')
        else:
            messages.error(request, 'Contraseña actual incorrecta')
    
    return render(request, 'cambiar_password.html')

@staff_member_required
def reporte_pagos_pendientes(request):
    """Reporte de pagos pendientes"""
    pagos_pendientes = Pago.objects.filter(confirmado=False, fecha_vencimiento__lt=date.today())
    return render(request, 'reporte_pendientes.html', {'pagos': pagos_pendientes})

@staff_member_required
def reporte_socios_activos(request):
    """Reporte de socios activos por plan"""
    socios_por_plan = Socio.objects.filter(activo=True).values('plan_actual__nombre').annotate(
        total=Count('id'))
    return render(request, 'reporte_socios_activos.html', {'reporte': socios_por_plan})

@staff_member_required
def reporte_ingresos_mensuales(request):
    """Reporte de ingresos mensuales para el año actual"""
    hoy = date.today()
    ingresos = []
    
    for mes in range(1, 13):
        total = Pago.objects.filter(
            fecha_pago__year=hoy.year,
            fecha_pago__month=mes,
            confirmado=True
        ).aggregate(total=Sum('monto'))['total'] or 0
        ingresos.append({'mes': mes, 'total': total})
    
    return render(request, 'reporte_ingresos.html', {'ingresos': ingresos, 'anio': hoy.year})

@staff_member_required
def exportar_excel(request):
    """Exportar datos de socios a Excel"""
    socios = Socio.objects.filter(activo=True).values(
        'cedula', 'nombres', 'apellidos', 'telefono', 
        'ciudad__nombre', 'plan_actual__nombre', 'fecha_registro'
    )
    
    df = pd.DataFrame(list(socios))
    output = io.BytesIO()
    
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Socios', index=False)
    
    output.seek(0)
    response = HttpResponse(output, content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename=socios_gimnasio.xlsx'
    return response

@staff_member_required
def exportar_pdf(request):
    """Exportar reporte de pagos a PDF"""
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="reporte_pagos.pdf"'
    
    p = canvas.Canvas(response, pagesize=letter)
    p.drawString(100, 750, "Reporte de Pagos - Gimnasio Ecuador")
    
    pagos = Pago.objects.filter(confirmado=True)[:50]
    y = 700
    for pago in pagos:
        p.drawString(50, y, f"{pago.socio.nombres} - ${pago.monto} - {pago.fecha_pago}")
        y -= 20
    
    p.showPage()
    p.save()
    return response

def descargar_comprobante(request, pago_id):
    """Descargar comprobante de pago"""
    pago = get_object_or_404(Pago, id=pago_id)
    
    if request.user != pago.socio.usuario and not request.user.is_staff:
        messages.error(request, 'No tienes permiso')
        return redirect('control_pagos')
    
    if pago.comprobante:
        return FileResponse(pago.comprobante.open(), as_attachment=True)
    else:
        messages.error(request, 'No hay comprobante adjunto')
        return redirect('control_pagos')

def buscar_socios(request):
    """API de búsqueda de socios (AJAX)"""
    query = request.GET.get('q', '')
    socios = Socio.objects.filter(
        Q(nombres__icontains=query) | Q(cedula__icontains=query),
        activo=True
    )[:10]
    
    resultados = [{
        'id': s.id,
        'nombre': f"{s.nombres} {s.apellidos}",
        'cedula': s.cedula,
        'plan': s.plan_actual.nombre if s.plan_actual else 'Sin plan'
    } for s in socios]
    
    return JsonResponse({'socios': resultados})

def api_ciudades(request):
    """API para obtener ciudades de Ecuador"""
    ciudades = CiudadEcuador.objects.all().values('id', 'nombre', 'provincia')
    return JsonResponse({'ciudades': list(ciudades)})

def api_planes(request):
    """API para obtener planes de entrenamiento"""
    planes = PlanEntrenamiento.objects.all().values('id', 'nombre', 'precio_mensual', 'descripcion')
    return JsonResponse({'planes': list(planes)})