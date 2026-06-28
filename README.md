# 👤 Sistema de Control de Asistencia por Reconocimiento Facial IA

Este es un sistema web inteligente desarrollado en **Django** y **OpenCV** para el control y registro de asistencia automatizado en tiempo real, utilizando el clasificador de patrones locales binarios (LBPH) y una base de datos relacional **PostgreSQL**.

---

## 🚀 Características Clave

* **Monitoreo en Tiempo Real (Streaming)**: Feed de video en vivo de cámara web procesando rostros de manera simultánea.
* **Entrenamiento Local Integrado**: Captura automática de datasets de 30 muestras en diferentes ángulos y compilación del clasificador de patrones locales binarios (LBPH) a formato YAML (`trainer.yml`).
* **Lógica Avanzada de Asistencias**:
  * Detección automática de ingresos y salidas con margen de seguridad.
  * Clasificación automática de estados: *Presente*, *Atraso* y *Ausente* basada en horas límite.
  * Manejo del día operativo dinámico mediante hora de corte personalizada (útil para turnos nocturnos o de madrugada).
* **Dashboard Analítico**: Gráficos semanales dinámicos implementados con **Chart.js** y actualización asíncrona mediante **AJAX Polling** de KPIs principales.
* **Seguridad Estricta**: Estructura lista para entornos mediante variables de entorno para claves del sistema y credenciales de base de datos.
* **Suite de Pruebas Integrada**: Cobertura de tests unitarios para verificar el comportamiento de los modelos, vistas y endpoints de datos.

---

## 🛠️ Tecnologías Utilizadas

* **Backend**: Python 3.10+ & Django 6.0.6
* **Visión por Computadora**: OpenCV (`opencv-contrib-python` v4.13.0)
* **Base de Datos**: PostgreSQL
* **Frontend**: HTML5, Vanilla CSS3 (Glassmorphism & Dark sidebar), JavaScript ES6 (fetch API)
* **Gráficos**: Chart.js

---

## 📂 Estructura Principal del Proyecto

```
face_attendance/
├── manage.py                  # Utilidad de comandos de Django
├── requirements.txt           # Dependencias requeridas del proyecto
├── .gitignore                 # Exclusión de archivos (entorno virtual, datos sensibles)
├── README.md                  # Documentación del proyecto (este archivo)
├── face_attendance/           # Directorio de configuración del proyecto
│   ├── settings.py            # Configuraciones generales e integración PostgreSQL
│   └── urls.py                # Enrutador de URLs global
├── attendance/                # Aplicación principal del sistema
│   ├── models.py              # Modelos relacionales de Persona y Asistencia
│   ├── views.py               # Lógica de vistas y endpoints AJAX
│   ├── urls.py                # Enrutador de URLs interno de la app
│   ├── camera.py              # Capturador de imágenes para dataset (30 muestras)
│   ├── video_stream.py        # Streamer biométrico en vivo y detector de asistencias
│   ├── recognizer.py          # Entrenador matemático LBPH
│   ├── face_detector.py       # Detector de caras Haar Cascades
│   └── tests.py               # Suite de pruebas unitarias
├── templates/                 # Plantillas HTML
│   ├── base.html              # Layout estructural principal
│   ├── dashboard.html         # Panel principal con gráficas y KPIs
│   ├── personas/              # Gestión de usuarios (listar, crear, borrar)
│   ├── asistencias/           # Historial transaccional de marcas
│   └── camera/                # Interfaces de transmisión de video
├── static/                    # Archivos estáticos (CSS y JS)
└── media/                     # Archivos de media (foto_referencia de usuarios)
```

---

## ⚙️ Requisitos Previos e Instalación

### 1. Clonar el repositorio
```bash
git clone <URL_DE_TU_REPOSITORIO_GITHUB>
cd face_attendance
```

### 2. Configurar el Entorno Virtual
Crea y activa el entorno virtual para mantener las dependencias aisladas del sistema global:

**En Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**En macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Instalar Dependencias
Instala todas las librerías necesarias con el gestor de paquetes `pip` a partir de `requirements.txt`:
```bash
pip install -r requirements.txt
```

### 4. Configurar la Base de Datos (PostgreSQL)
Asegúrate de tener instalado PostgreSQL y de haber creado una base de datos para el proyecto. Puedes configurar los accesos mediante variables de entorno en tu sistema operativo o archivo local `.env`:

* `DB_NAME`: Nombre de la base de datos (Ej: `db_proyectoface`)
* `DB_USER`: Tu usuario de Postgres (Ej: `postgres`)
* `DB_PASSWORD`: Contraseña del usuario de tu Postgres (Ej: `095746`)
* `DB_HOST`: Host de conexión (Ej: `localhost`)
* `DB_PORT`: Puerto de conexión (Ej: `5432`)

### 5. Aplicar Migraciones
Ejecuta las migraciones de Django para crear la estructura de tablas en tu base de datos PostgreSQL:
```bash
python manage.py migrate
```

### 6. Iniciar el Servidor de Desarrollo
```bash
python manage.py runserver
```
Accede al sistema desde tu navegador en la dirección: `http://127.0.0.1:8000/`

---

## 👤 Flujo de Uso del Sistema

1. **Crear Ficha de Usuario**: Ingresa al menú **Usuarios** y haz clic en **Registrar Nueva Persona**. Ingresa la identificación (cédula), nombres y apellidos. Sube una foto base o usa tu cámara web para capturarla directamente.
2. **Escanear Rostro (Dataset)**: Junto al usuario creado en la lista, haz clic en **Escanear Rostro**. El sistema abrirá la webcam y tomará automáticamente **30 fotos en ráfaga** del rostro del usuario desde diferentes ángulos y gestos para asegurar la precisión.
3. **Entrenar la Inteligencia Actor**: Tras finalizar la captura de fotos, haz clic en **Finalizar Captura y Entrenar IA**. Esto compilará el archivo binario del clasificador de patrones locales binarios (`trainer.yml`) en la carpeta `data/trainers/`.
4. **Registrar Asistencias en Vivo**: Ve a la sección **Cámara en Vivo**. El sistema iniciará la detección facial. Al reconocer a una persona autorizada con un porcentaje de exactitud seguro, guardará automáticamente su **ingreso** (y su estado de puntualidad) o su **salida**, mostrando la retroalimentación inmediata en la consola de logs.
