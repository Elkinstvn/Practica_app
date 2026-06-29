import cv2
import os
import numpy as np
import datetime
from django.conf import settings
from django.utils import timezone
from .models import Persona, Asistencia


# Variable en memoria volátil para transferir logs inmediatos hacia AJAX sin saturar la BD
LIVE_LOGS_CACHE = []

# ==============================================================================
# CONFIGURACIÓN PERSONALIZADA DE HORAS Y REINICIO
# ==============================================================================
HORA_REINICIO_SISTEMA = 4  

# NUEVA: Hora máxima permitida para marcar 'Presente'. Pasado este tiempo es 'Atraso'
HORA_LIMITE_ENTRADA = "08:05:00"  # Cambia esta hora según tu política de la empresa

HORA_ENTRADA_PRUEBA = None  # Poner un string como "08:15:00" solo para pruebas. None = hora real del sistema.
HORA_SALIDA_PRUEBA  = "16:43:00"  # Poner un string como "17:00:00" solo para pruebas. None = hora real del sistema.
# ==============================================================================

class RealTimeBiometricStream:
    """
    Orquesta la captura, procesamiento de detección, evaluación predictiva
    del modelo entrenado LBPH e inserción automática de transacciones de asistencia.
    """
    def __init__(self):
        self.video = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        self.detector = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        self.recognizer = cv2.face.LBPHFaceRecognizer_create()
        
        self.trainer_path = os.path.join(settings.BASE_DIR, 'data', 'trainers', 'trainer.yml')
        self.model_loaded = False
        
        if os.path.exists(self.trainer_path):
            self.recognizer.read(self.trainer_path)
            self.model_loaded = True

    def __del__(self):
        if self.video.isOpened():
            self.video.release()

    def _generator(self):
        global LIVE_LOGS_CACHE
        while True:
            success, frame = self.video.read()
            if not success:
                break

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            # Parámetros balanceados: minSize=90x90 para dar rango de movimiento, scaleFactor=1.1 para precisión
            faces = self.detector.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(90, 90))

            for (x, y, w, h) in faces:
                cv2.rectangle(frame, (x, y), (x+w, y+h), (255, 99, 37), 2)
                
                if self.model_loaded:
                    label_id, confidence = self.recognizer.predict(gray[y:y+h, x:x+w])
                    # Debug en consola para calibrar el umbral en tiempo real
                    print(f"[IA] ID detectado: {label_id} | Distancia (Confianza): {confidence:.2f}")
                    
                    if confidence < 48:
                        try:
                            persona = Persona.objects.get(id=label_id)
                            nombre_display = f"{persona.apellidos} {persona.nombres}"
                            
                            exactitud = round(100 - (confidence / 2))
                            if exactitud < 0: exactitud = 10
                            # Mostramos la distancia cruda también en pantalla para calibrar
                            conf_text = f"{exactitud}% (Dist: {int(confidence)})"
                            
                            # -------------------------------------------------------------
                            # CÁLCULO LOGÍSTICO DEL DÍA OPERATIVO SEGÚN HORA DE CORTE
                            # -------------------------------------------------------------
                            momento_actual = timezone.localtime()  # Obtiene fecha y hora del sistema
                            
                            if momento_actual.hour < HORA_REINICIO_SISTEMA:
                                fecha_operativa = (momento_actual - datetime.timedelta(days=1)).date()
                            else:
                                fecha_operativa = momento_actual.date()
                            # -------------------------------------------------------------

                            # Buscar si ya tiene asistencia asignada a esa fecha operativa
                            asistencia_existente = Asistencia.objects.filter(persona=persona, fecha=fecha_operativa).first()
                            
                            if not asistencia_existente:
                                # -------------------------------------------------------------
                                # ENTRADA (Lógica de Evaluación de Atrasos Autónoma)
                                # -------------------------------------------------------------
                                if HORA_ENTRADA_PRUEBA:
                                    hora_entrada = datetime.datetime.strptime(HORA_ENTRADA_PRUEBA, "%H:%M:%S").time()
                                else:
                                    hora_entrada = momento_actual.time()

                                # Comparación con la hora límite establecida
                                limite = datetime.datetime.strptime(HORA_LIMITE_ENTRADA, "%H:%M:%S").time()
                                if hora_entrada > limite:
                                    estado_actual = 'Atraso'
                                    mensaje_log = 'Atraso registrado'
                                else:
                                    estado_actual = 'Presente'
                                    mensaje_log = 'Ingreso registrado'

                                nueva_asistencia = Asistencia.objects.create(
                                    persona=persona,
                                    fecha=fecha_operativa,  
                                    hora=hora_entrada,
                                    estado=estado_actual  # Inserción dinámica del estado evaluado
                                )
                                log_entry = {
                                    'cedula': persona.cedula,
                                    'nombre': nombre_display,
                                    'hora': nueva_asistencia.hora.strftime("%H:%M:%S"),
                                    'mensaje': mensaje_log
                                }
                                LIVE_LOGS_CACHE.append(log_entry)
                            else:
                                # -------------------------------------------------------------
                                # SALIDA
                                # -------------------------------------------------------------
                                if HORA_SALIDA_PRUEBA:
                                    hora_salida = datetime.datetime.strptime(HORA_SALIDA_PRUEBA, "%H:%M:%S").time()
                                else:
                                    hora_salida = momento_actual.time()
                                
                                # Margen de seguridad de 10 segundos
                                t_ingreso = (asistencia_existente.hora.hour * 3600 + 
                                             asistencia_existente.hora.minute * 60 + 
                                             asistencia_existente.hora.second)
                                t_actual = (hora_salida.hour * 3600 + 
                                            hora_salida.minute * 60 + 
                                            hora_salida.second)
                                
                                if t_actual < t_ingreso:
                                    t_actual += 86400  # 24 horas en segundos

                                if t_actual - t_ingreso > 10:
                                    asistencia_existente.hora_salida = hora_salida
                                    asistencia_existente.save()
                                    
                                    log_entry = {
                                        'cedula': persona.cedula,
                                        'nombre': nombre_display,
                                        'hora': hora_salida.strftime("%H:%M:%S"),
                                        'mensaje': 'Salida registrada'
                                    }
                                    if (len(LIVE_LOGS_CACHE) == 0 or 
                                        LIVE_LOGS_CACHE[-1]['nombre'] != log_entry['nombre'] or 
                                        LIVE_LOGS_CACHE[-1]['mensaje'] != log_entry['mensaje'] or 
                                        LIVE_LOGS_CACHE[-1]['hora'] != log_entry['hora']):
                                        LIVE_LOGS_CACHE.append(log_entry)
                                else:
                                    log_entry = {
                                        'cedula': persona.cedula,
                                        'nombre': nombre_display,
                                        'hora': hora_salida.strftime("%H:%M:%S"),
                                        'mensaje': 'Ya marcó ingreso'
                                    }
                                    if (len(LIVE_LOGS_CACHE) == 0 or 
                                        LIVE_LOGS_CACHE[-1]['nombre'] != log_entry['nombre'] or 
                                        LIVE_LOGS_CACHE[-1]['mensaje'] != log_entry['mensaje']):
                                        LIVE_LOGS_CACHE.append(log_entry)
                                
                            if len(LIVE_LOGS_CACHE) > 8:
                                LIVE_LOGS_CACHE.pop(0)
                                    
                            cv2.rectangle(frame, (x, y), (x+w, y+h), (16, 185, 129), 2)
                            cv2.putText(frame, f"{nombre_display} ({conf_text})", (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (16, 185, 129), 2)
                        except Persona.DoesNotExist:
                            pass
                    else:
                        cv2.putText(frame, "Desconocido", (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (239, 68, 68), 2)
                else:
                    cv2.putText(frame, "Modelo IA No Entrenado", (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 165, 255), 2)

            ret, jpeg = cv2.imencode('.jpg', frame)
            if not ret:
                break

            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n\r\n')

    def stream(self):
        try:
            yield from self._generator()
        finally:
            if self.video.isOpened():
                self.video.release()