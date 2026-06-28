from django.contrib import admin
from .models import Persona, Asistencia

@admin.register(Persona)
class PersonaAdmin(admin.ModelAdmin):
    list_display = ('cedula', 'apellidos', 'nombres', 'fecha_registro')
    search_fields = ('cedula', 'apellidos', 'nombres')
    list_filter = ('fecha_registro',)

@admin.register(Asistencia)
class AsistenciaAdmin(admin.ModelAdmin):
    list_display = ('persona', 'fecha', 'hora', 'hora_salida', 'estado')
    search_fields = ('persona__cedula', 'persona__apellidos', 'estado')
    list_filter = ('fecha', 'estado')