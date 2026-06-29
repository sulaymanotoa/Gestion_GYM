# core/models.py
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from datetime import date

class CiudadEcuador(models.Model):
    nombre = models.CharField(max_length=100)
    provincia = models.CharField(max_length=100)
    
    def __str__(self):
        return f"{self.nombre}, {self.provincia}"

class PlanEntrenamiento(models.Model):
    TIPO_PLAN = [
        ('BASICO', 'Básico - $25'),
        ('ESTANDAR', 'Estándar - $40'),
        ('PREMIUM', 'Premium - $60'),
        ('VIP', 'VIP - $100'),
    ]
    
    nombre = models.CharField(max_length=50, choices=TIPO_PLAN)
    descripcion = models.TextField()
    duracion_meses = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(12)])
    precio_mensual = models.DecimalField(max_digits=10, decimal_places=2)
    
    def __str__(self):
        return f"{self.get_nombre_display()} - ${self.precio_mensual}"

class Socio(models.Model):
    usuario = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True)
    cedula = models.CharField(max_length=10, unique=True, verbose_name="Cédula Ecuatoriana")
    nombres = models.CharField(max_length=100)
    apellidos = models.CharField(max_length=100)
    telefono = models.CharField(max_length=15)
    direccion = models.TextField()
    ciudad = models.ForeignKey(CiudadEcuador, on_delete=models.SET_NULL, null=True)
    fecha_nacimiento = models.DateField()
    fecha_registro = models.DateField(auto_now_add=True)
    plan_actual = models.ForeignKey(PlanEntrenamiento, on_delete=models.SET_NULL, null=True)
    activo = models.BooleanField(default=True)
    
    @property
    def edad(self):
        today = date.today()
        return today.year - self.fecha_nacimiento.year - (
            (today.month, today.day) < (self.fecha_nacimiento.month, self.fecha_nacimiento.day)
        )
    
    def __str__(self):
        return f"{self.nombres} {self.apellidos} - {self.cedula}"

class Pago(models.Model):
    METODO_PAGO = [
        ('EFECTIVO', 'Efectivo'),
        ('TRANSFERENCIA', 'Transferencia'),
        ('TARJETA', 'Tarjeta'),
    ]
    
    socio = models.ForeignKey(Socio, on_delete=models.CASCADE, related_name='pagos')
    monto = models.DecimalField(max_digits=10, decimal_places=2)
    fecha_pago = models.DateField(auto_now_add=True)
    fecha_vencimiento = models.DateField()
    metodo_pago = models.CharField(max_length=20, choices=METODO_PAGO)
    comprobante = models.FileField(upload_to='comprobantes/', null=True, blank=True)
    confirmado = models.BooleanField(default=False)
    
    def __str__(self):
        return f"Pago de {self.socio} - ${self.monto}"

class RutinaEjercicio(models.Model):
    socio = models.ForeignKey(Socio, on_delete=models.CASCADE, related_name='rutinas')
    dia_semana = models.IntegerField(choices=[(1, 'Lunes'), (2, 'Martes'), (3, 'Miércoles'), 
                                                (4, 'Jueves'), (5, 'Viernes'), (6, 'Sábado')])
    ejercicio = models.CharField(max_length=200)
    series = models.IntegerField()
    repeticiones = models.CharField(max_length=50)
    peso_recomendado = models.CharField(max_length=50, blank=True)
    
    class Meta:
        ordering = ['dia_semana']
    
    def __str__(self):
        return f"{self.socio} - Día {self.dia_semana}: {self.ejercicio}"