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

        # Cargar el clasificador pre-entrenado de OpenCV para detección facial
        cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        face_cascade = cv2.CascadeClassifier(cascade_path)

        count = 0
        time.sleep(1) # Estabilización del sensor óptico

        while count < 30:
            success, frame = self.video.read()
            if not success:
                break

            # Transforma a escala de grises para remover ruidos e iluminación cromática
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            # Detecta objetos de diferentes tamaños en la imagen de entrada. 
            faces = face_cascade.detectMultiScale(gray, scaleFactor=1.3, minNeighbors=5, minSize=(100, 100))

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
                cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                cv2.putText(frame, f"Capturando Muestra: {count}/30", (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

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