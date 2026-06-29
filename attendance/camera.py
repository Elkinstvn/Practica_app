import cv2
import os
import time
from django.conf import settings

class FaceCaptureCamera:
    """
    Controla el acceso físico a la cámara y gestiona la captura secuencial
    de fotogramas destinados al dataset del entrenamiento LBPH.
    """
    def __init__(self):
        # Inicializa el driver de captura de video
        self.video = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
    def __del__(self):
        # Libera el hardware de video de forma segura al destruir la instancia
        if self.video.isOpened():
            self.video.release()

    def _generator(self, persona_id):
        # Directorio seguro de almacenamiento
        dataset_dir = os.path.join(settings.BASE_DIR, 'data', 'datasets')
        if not os.path.exists(dataset_dir):
            os.makedirs(dataset_dir)

        # Cargar clasificadores pre-entrenados
        frontal_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        profile_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_profileface.xml')

        count = 0
        
        # =================================================================
        # CONFIGURACIÓN DE TIEMPOS
        # =================================================================
        TIEMPO_ENTRE_FOTOS = 0.85
        TIEMPO_CUENTA_REGRESIVA = 5.0 # Segundos de preparación antes de iniciar
        
        inicio_stream = time.time()
        last_capture_time = time.time()
        # =================================================================

        while count < 30:
            success, frame = self.video.read()
            if not success:
                break

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Calculamos cuánto tiempo ha pasado desde que se encendió la cámara
            tiempo_transcurrido = time.time() - inicio_stream

            # =================================================================
            # FASE 1: CUENTA REGRESIVA INICIAL (Sin tomar fotos)
            # =================================================================
            if tiempo_transcurrido < TIEMPO_CUENTA_REGRESIVA:
                segundos_restantes = int(TIEMPO_CUENTA_REGRESIVA - tiempo_transcurrido) + 1
                texto_cuenta = f"Alistese... {segundos_restantes}"
                
                # Cálculos para centrar el texto dinámicamente en la pantalla
                text_size = cv2.getTextSize(texto_cuenta, cv2.FONT_HERSHEY_SIMPLEX, 1.5, 3)[0]
                text_x = (frame.shape[1] - text_size[0]) // 2
                text_y = (frame.shape[0] + text_size[1]) // 2

                # Mostramos el texto centrado en color rojo
                cv2.putText(frame, texto_cuenta, (text_x, text_y), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 255), 3)
                
                # Mantenemos reseteado el last_capture_time para que no salte apenas termine la cuenta
                last_capture_time = time.time()

            # =================================================================
            # FASE 2: PROCESO DE CAPTURA NORMAL
            # =================================================================
            else:
                if count < 10:
                    instruccion = "MIRE DE FRENTE [Etapa 1/3]"
                    color_guia = (0, 255, 0) # Verde
                elif count < 20:
                    instruccion = "GIRE A LA IZQUIERDA [Etapa 2/3]"
                    color_guia = (255, 191, 0) # Celeste
                else:
                    instruccion = "GIRE A LA DERECHA [Etapa 3/3]"
                    color_guia = (0, 165, 255) # Naranja

                faces = frontal_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=6, minSize=(120, 120))
                
                if len(faces) == 0 and count >= 10:
                    faces = profile_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=6, minSize=(120, 120))
                    
                    if len(faces) == 0:
                        flipped_gray = cv2.flip(gray, 1)
                        flipped_faces = profile_cascade.detectMultiScale(flipped_gray, scaleFactor=1.1, minNeighbors=6, minSize=(120, 120))
                        if len(flipped_faces) > 0:
                            faces = []
                            w_frame = frame.shape[1]
                            for (xf, yf, wf, hf) in flipped_faces:
                                faces.append([w_frame - xf - wf, yf, wf, hf])

                for (x, y, w, h) in faces:
                    cv2.rectangle(frame, (x, y), (x+w, y+h), color_guia, 2)
                    cv2.putText(frame, f"Capturando Muestra: {count}/30", (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color_guia, 2)
                    
                    # Temporizador para no capturar de golpe
                    if time.time() - last_capture_time >= TIEMPO_ENTRE_FOTOS:
                        count += 1
                        face_roi = gray[y:y+h, x:x+w]
                        file_name = f"User.{persona_id}.{count}.jpg"
                        file_path = os.path.join(dataset_dir, file_name)
                        
                        cv2.imwrite(file_path, face_roi)
                        last_capture_time = time.time() # Reiniciar reloj
                    
                    break 

                cv2.putText(frame, instruccion, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color_guia, 2)

            # Empaquetamos y enviamos el frame a la web
            ret, jpeg = cv2.imencode('.jpg', frame)
            if not ret:
                break
                
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n\r\n')
            
            # Mantenemos el feed rápido y sin tirones
            time.sleep(0.03)

    def generate_face_dataset(self, persona_id):
        try:
            yield from self._generator(persona_id)
        finally:
            if self.video.isOpened():
                self.video.release()