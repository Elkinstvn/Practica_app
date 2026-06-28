from django.db import models
from django.utils import timezone

class Persona(models.Model):
    """
    Representa a los estudiantes, docentes o personal administrativo
    cuyo rostro será registrado y entrenado en el sistema biométrico.
    """
    cedula = models.CharField(max_length=10, unique=True, verbose_name="Cédula/DNI")
    nombres = models.CharField(max_length=100, verbose_name="Nombres")
    apellidos = models.CharField(max_length=100, verbose_name="Apellidos")
    foto_referencia = models.ImageField(upload_to='reference_faces/', null=True, blank=True, verbose_name="Foto de Referencia Principal")
    fecha_registro = models.DateTimeField(default=timezone.now, verbose_name="Fecha de Registro")

    class Meta:
        verbose_name = "Persona"
        verbose_name_plural = "Personas"
        ordering = ['-fecha_registro']

    def __str__(self):
        return f"{self.apellidos} {self.nombres} ({self.cedula})"


class Asistencia(models.Model):
    """
    Almacena las marcas transaccionales automáticas producidas 
    por la coincidencia positiva del motor de reconocimiento facial.
    """
    ESTADOS_CHOICES = [
        ('Presente', 'Presente'),
        ('Atraso', 'Atraso'),
        ('Ausente', 'Ausente'),
    ]

    persona = models.ForeignKey(Persona, on_delete=models.CASCADE, related_name='asistencias', verbose_name="Persona")
    fecha = models.DateField(default=timezone.localdate, verbose_name="Fecha de Registro")
    hora = models.TimeField(default=timezone.localtime, verbose_name="Hora de Registro")
    hora_salida = models.TimeField(null=True, blank=True, verbose_name="Hora de Salida")
    estado = models.CharField(max_length=15, choices=ESTADOS_CHOICES, default='Presente', verbose_name="Estado de Asistencia")

    class Meta:
        verbose_name = "Asistencia"
        verbose_name_plural = "Asistencias"
        ordering = ['-fecha', '-hora']
        # Evita duplicidad a nivel de Base de Datos para el mismo día
        unique_together = ('persona', 'fecha')

    def __str__(self):
        salida_str = self.hora_salida.strftime("%H:%M:%S") if self.hora_salida else "—"
        return f"{self.persona.cedula} - {self.fecha} (Ingreso: {self.hora} | Salida: {salida_str}) - {self.estado}"