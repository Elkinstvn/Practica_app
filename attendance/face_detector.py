import cv2

class FaceDetector:
    """
    Abstracción matemática que envuelve el método de detección de Viola-Jones
    utilizando clasificadores basados en cascadas de características Haar.
    """
    def __init__(self):
        # Carga el xml nativo distribuido oficialmente por OpenCV
        self.cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        self.detector = cv2.CascadeClassifier(self.cascade_path)

    def detect(self, gray_frame):
        """
        Retorna una lista de arreglos que corresponden a los bounding boxes [x, y, w, h] 
        de los rostros localizados geométricamente en la imagen.
        """
        # detectMultiScale analiza la pirámide de imágenes para escalabilidad del rostro
        faces = self.detector.detectMultiScale(
            gray_frame,
            scaleFactor=1.2,
            minNeighbors=5,
            minSize=(80, 80)
        )
        return faces