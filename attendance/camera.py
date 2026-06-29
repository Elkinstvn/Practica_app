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
        # Inicializa el driver de captura de video (0 suele ser el index por defecto de Windows 11)
        self.video = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
    def __del__(self):
        # Libera el hardware de video de forma segura al destruir la instancia
        if self.video.isOpened():
            self.video.release()

    def _generator(self, persona_id):
        """
        Captura de manera continua 30 muestras del rostro del usuario, las transforma
        a escala de grises, extrae la región de interés y las almacena localmente.
        """
        # Directorio seguro de almacenamiento
        dataset_dir = os.path.join(settings.BASE_DIR, 'data', 'datasets')
        if not os.path.exists(dataset_dir):
            os.makedirs(dataset_dir)

        # Cargar clasificadores pre-entrenados: Frontal y Perfil
        frontal_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        profile_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_profileface.xml')

        count = 0
        time.sleep(1) # Estabilización del sensor óptico

        while count < 30:
            success, frame = self.video.read()
            if not success:
                break

            # Transforma a escala de grises
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Determinamos la instrucción visual según el número de muestras capturadas
            if count < 10:
                instruccion = "MIRE DE FRENTE [Etapa 1/3]"
                color_guia = (0, 255, 0) # Verde
            elif count < 20:
                instruccion = "GIRE A LA IZQUIERDA [Etapa 2/3]"
                color_guia = (255, 191, 0) # Celeste/Azul claro
            else:
                instruccion = "GIRE A LA DERECHA [Etapa 3/3]"
                color_guia = (0, 165, 255) # Naranja/Amarillo

            # Búsqueda de rostros de forma adaptativa y precisa:
            # 1. Intentar clasificador frontal con ajuste ceñido (scaleFactor=1.1, minNeighbors=6, minSize=120x120)
            faces = frontal_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=6, minSize=(120, 120))
            
            # 2. Si no encuentra y estamos buscando perfiles (muestras 11 a 30), intentar clasificador de perfil
            if len(faces) == 0 and count >= 10:
                # Perfil derecho estándar
                faces = profile_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=6, minSize=(120, 120))
                
                # 3. Si sigue en 0, intentamos perfil izquierdo espejando la imagen
                if len(faces) == 0:
                    flipped_gray = cv2.flip(gray, 1)
                    flipped_faces = profile_cascade.detectMultiScale(flipped_gray, scaleFactor=1.1, minNeighbors=6, minSize=(120, 120))
                    # Si detecta en la imagen espejada, reconstruimos las coordenadas originales
                    if len(flipped_faces) > 0:
                        faces = []
                        w_frame = frame.shape[1]
                        for (xf, yf, wf, hf) in flipped_faces:
                            # Re-mapear x al eje original no-espejado
                            x_original = w_frame - xf - wf
                            faces.append([x_original, yf, wf, hf])

            for (x, y, w, h) in faces:
                count += 1
                # Recorta la Región de Interés (ROI) exacta del rostro detectado
                face_roi = gray[y:y+h, x:x+w]
                # Nombrado estandarizado indexado: User.[ID_PERSONA].[CORRELATIVO_FOTO].jpg
                file_name = f"User.{persona_id}.{count}.jpg"
                file_path = os.path.join(dataset_dir, file_name)
                
                # Guarda la muestra fotográfica formateada en disco duro
                cv2.imwrite(file_path, face_roi)
                
                # Renderiza una guía visual en el feed
                cv2.rectangle(frame, (x, y), (x+w, y+h), color_guia, 2)
                cv2.putText(frame, f"Capturando Muestra: {count}/30", (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color_guia, 2)
                
            # Renderizar el texto de instrucción arriba en el centro del frame
            cv2.putText(frame, instruccion, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color_guia, 2)

            # Ofrece retroalimentación del buffer de imágenes procesadas
            ret, jpeg = cv2.imencode('.jpg', frame)
            if not ret:
                break
                
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n\r\n')
            
            time.sleep(0.1) # Pausa controlada para capturas en diferentes ángulos

    def generate_face_dataset(self, persona_id):
        try:
            yield from self._generator(persona_id)
        finally:
            if self.video.isOpened():
                self.video.release()