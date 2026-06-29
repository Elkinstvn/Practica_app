from django.shortcuts import render, redirect, get_object_or_404
from django.http import StreamingHttpResponse, JsonResponse
from django.contrib import messages
from django.utils import timezone
from .models import Persona, Asistencia
from .forms import PersonaForm
from .camera import FaceCaptureCamera
from .video_stream import RealTimeBiometricStream, LIVE_LOGS_CACHE
import datetime
import os
import glob
from django.conf import settings

# Constante de desfase operativo (Debe coincidir con la de tu video_stream.py)
HORA_REINICIO_SISTEMA = 4

def obtener_fecha_operativa():
    """Calcula el día operativo actual considerando la hora de corte personalizada."""
    momento_actual = timezone.localtime()
    if momento_actual.hour < HORA_REINICIO_SISTEMA:
        return (momento_actual - datetime.timedelta(days=1)).date()
    return momento_actual.date()

def dashboard_view(request):
    """
    Calcula los KPIs e inyecta la serie cronológica para Chart.js considerando el día operativo.
    """
    fecha_hoy = obtener_fecha_operativa()
    total_personas = Persona.objects.count()
    asistencias_hoy_count = Asistencia.objects.filter(fecha=fecha_hoy).count()
    total_asistencias = Asistencia.objects.count()
    ultimas_asistencias = Asistencia.objects.filter(fecha=fecha_hoy).order_by('-hora')[:5]

    # Construcción analítica de los últimos 7 días
    dias_labels = []
    conteos_dias = []
    for i in range(6, -1, -1):
        dia = fecha_hoy - datetime.timedelta(days=i)
        dias_labels.append(dia.strftime("%A"))
        conteos_dias.append(Asistencia.objects.filter(fecha=dia).count())

    context = {
        'total_personas': total_personas,
        'asistencias_hoy_count': asistencias_hoy_count,
        'total_asistencias': total_asistencias,
        'ultimas_asistencias': ultimas_asistencias,
        'dias_labels': dias_labels,
        'conteos_dias': conteos_dias,
    }
    return render(request, 'dashboard.html', context)

def persona_list_view(request):
    personas = Persona.objects.all()
    return render(request, 'personas/list.html', {'personas': personas})

def persona_delete_view(request, persona_id):
    try:
        persona = Persona.objects.get(id=persona_id)
    except Persona.DoesNotExist:
        messages.warning(request, "El usuario que intenta eliminar ya no existe o ya fue eliminado.")
        return redirect('persona_list')

    if request.method == 'POST':
        dataset_dir = os.path.join(settings.BASE_DIR, 'data', 'datasets')
        for f in glob.glob(os.path.join(dataset_dir, f"User.{persona.id}.*.jpg")):
            try:
                os.remove(f)
            except OSError:
                pass
        
        nombre_completo = f"{persona.nombres} {persona.apellidos}"
        persona.delete()
        messages.success(request, f"Se ha eliminado a {nombre_completo} y sus datos biométricos del sistema.")
        return redirect('persona_list')
        
    return render(request, 'personas/delete_confirm.html', {'persona': persona})

def persona_create_view(request):
    if request.method == 'POST':
        form = PersonaForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Ficha de la persona creada con éxito.")
            return redirect('persona_list')
    else:
        form = PersonaForm()
    return render(request, 'personas/create.html', {'form': form})

def asistencia_list_view(request):
    asistencias = Asistencia.objects.all()
    return render(request, 'asistencias/list.html', {'asistencias': asistencias})

def live_stream_view(request):
    return render(request, 'camera/live.html')

# ENDPOINTS DE SUBTRANSMISIÓN OPTOMÉTRICA HTTP
def video_feed_view(request):
    return StreamingHttpResponse(RealTimeBiometricStream().stream(),
                                 content_type='multipart/x-mixed-replace; boundary=frame')

def capture_faces_feed_view(request, persona_id):
    return StreamingHttpResponse(FaceCaptureCamera().generate_face_dataset(persona_id),
                                 content_type='multipart/x-mixed-replace; boundary=frame')

def capture_faces_page_view(request, persona_id):
    persona = get_object_or_404(Persona, id=persona_id)
    return render(request, 'camera/capture_trigger.html', {'persona': persona})

def train_model_action_view(request):
    # Importación interna por si acaso cambiaste de nombre al archivo o clase
    from .recognizer import BiometricModelTrainer
    trainer = BiometricModelTrainer()
    resultado = trainer.train()
    messages.success(request, resultado)
    return redirect('persona_list')

# ENDPOINTS AJAX (POLLING CLIENTE ES6)
def ajax_latest_logs(request):
    return JsonResponse({'logs': LIVE_LOGS_CACHE})

# CAMBIO CRÍTICO: Renombrado a ajax_dashboard para que coincida exactamente con tu template URL
def ajax_dashboard(request):
    fecha_hoy = obtener_fecha_operativa()
    count = Asistencia.objects.filter(fecha=fecha_hoy).count()
    records = Asistencia.objects.filter(fecha=fecha_hoy).order_by('-hora')[:5]
    
    records_json = []
    for r in records:
        records_json.append({
            'cedula': r.persona.cedula,
            'nombre_completo': f"{r.persona.apellidos} {r.persona.nombres}",
            'hora': r.hora.strftime("%H:%M:%S") if r.hora else "—",
            'hora_salida': r.hora_salida.strftime("%H:%M:%S") if r.hora_salida else "—",
            'estado': r.estado
        })
        
    return JsonResponse({'asistencias_hoy_count': count, 'ultimas_asistencias': records_json})