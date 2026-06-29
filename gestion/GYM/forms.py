# core/forms.py
from django import forms
from django.core.exceptions import ValidationError
from .models import Socio, Pago, RutinaEjercicio, PlanEntrenamiento
import re

class RegistroSocioForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput, label='Contraseña')
    confirmar_password = forms.CharField(widget=forms.PasswordInput, label='Confirmar Contraseña')
    
    class Meta:
        model = Socio
        fields = ['cedula', 'nombres', 'apellidos', 'telefono', 'direccion', 
                 'ciudad', 'fecha_nacimiento', 'plan_actual']
        widgets = {
            'fecha_nacimiento': forms.DateInput(attrs={'type': 'date'}),
            'direccion': forms.Textarea(attrs={'rows': 3}),
        }
    
    def clean_cedula(self):
        cedula = self.cleaned_data['cedula']
        # Validación de cédula ecuatoriana
        if not cedula.isdigit() or len(cedula) != 10:
            raise ValidationError('La cédula debe tener 10 dígitos numéricos')
        
        # Algoritmo de validación de cédula ecuatoriana
        total = 0
        for i in range(9):
            digito = int(cedula[i])
            if i % 2 == 0:
                digito *= 2
                if digito > 9:
                    digito -= 9
            total += digito
        
        total = (10 - (total % 10)) % 10
        if total != int(cedula[9]):
            raise ValidationError('Cédula ecuatoriana inválida')
        
        return cedula
    
    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirmar = cleaned_data.get('confirmar_password')
        
        if password and confirmar and password != confirmar:
            raise ValidationError('Las contraseñas no coinciden')
        
        return cleaned_data

class PagoForm(forms.ModelForm):
    class Meta:
        model = Pago
        fields = ['monto', 'fecha_vencimiento', 'metodo_pago', 'comprobante']
        widgets = {
            'fecha_vencimiento': forms.DateInput(attrs={'type': 'date'}),
            'monto': forms.NumberInput(attrs={'step': '0.01', 'min': '0'}),
        }
    
    def clean_monto(self):
        monto = self.cleaned_data['monto']
        if monto <= 0:
            raise ValidationError('El monto debe ser mayor a 0')
        return monto

class RutinaForm(forms.ModelForm):
    class Meta:
        model = RutinaEjercicio
        fields = ['dia_semana', 'ejercicio', 'series', 'repeticiones', 'peso_recomendado']
        widgets = {
            'ejercicio': forms.TextInput(attrs={'placeholder': 'Ej: Press de banca'}),
        }