import cv2
import os
import numpy as np
from PIL import Image
from django.conf import settings

class BiometricModelTrainer:
    """
    Gestiona la compilación de las matrices de píxeles capturadas en el dataset
    y efectúa el entrenamiento matemático del clasificador LBPH.
    """
    def __init__(self):
        self.dataset_path = os.path.join(settings.BASE_DIR, 'data', 'datasets')
        self.trainer_dir = os.path.join(settings.BASE_DIR, 'data', 'trainers')
        self.recognizer = cv2.face.LBPHFaceRecognizer_create()

    def train(self):
        if not os.path.exists(self.trainer_dir):
            os.makedirs(self.trainer_dir)

        if not os.path.exists(self.dataset_path) or len(os.listdir(self.dataset_path)) == 0:
            return "Error: No existen capturas faciales dentro del dataset para entrenar."

        image_paths = [os.path.join(self.dataset_path, f) for f in os.listdir(self.dataset_path) if f.endswith('.jpg')]
        face_samples = []
        ids = []

        for image_path in image_paths:
            # Convierte y lee la imagen en escala de grises mediante Pillow de forma segura
            pil_image = Image.open(image_path).convert('L')
            numpy_image = np.array(pil_image, 'uint8')

            # El nombre del archivo sigue el patrón: User.[ID].[CORRELATIVO].jpg
            file_name = os.path.basename(image_path)
            try:
                persona_id = int(file_name.split('.')[1])
                face_samples.append(numpy_image)
                ids.append(persona_id)
            except (IndexError, ValueError):
                continue

        if len(face_samples) == 0:
            return "Error: El dataset contiene archivos corruptos o ilegibles."

        # Iniciar el entrenamiento matemático en el clasificador de patrones locales binarios
        self.recognizer.train(face_samples, np.array(ids))
        
        # Guardar el modelo compilado en formato binario estructurado YAML
        save_path = os.path.join(self.trainer_dir, 'trainer.yml')
        self.recognizer.write(save_path)

        return f"Éxito: Modelo IA entrenado correctamente. Rostros procesados: {len(np.unique(ids))}"