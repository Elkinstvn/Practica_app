from django import forms
from .models import Persona

class PersonaForm(forms.ModelForm):
    class Meta:
        model = Persona
        fields = ['cedula', 'nombres', 'apellidos', 'foto_referencia']
        widgets = {
            'cedula': forms.TextInput(attrs={'placeholder': 'Ej. 1726485930'}),
            'nombres': forms.TextInput(attrs={'placeholder': 'Ej. Juan Carlos'}),
            'apellidos': forms.TextInput(attrs={'placeholder': 'Ej. Pérez Armijos'}),
        }