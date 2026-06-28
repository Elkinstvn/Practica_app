from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),
    path('personas/', views.persona_list_view, name='persona_list'),
    path('personas/nuevo/', views.persona_create_view, name='persona_create'),
    path('personas/eliminar/<int:persona_id>/', views.persona_delete_view, name='persona_delete'),
    path('personas/capturar/<int:persona_id>/', views.capture_faces_page_view, name='capture_faces'),
    path('asistencias/', views.asistencia_list_view, name='asistencia_list'),
    path('camara/en-vivo/', views.live_stream_view, name='live_stream'),
    
    # Canales de Flujo Binario
    path('video_feed/', views.video_feed_view, name='video_feed'),
    path('capture_feed/<int:persona_id>/', views.capture_faces_feed_view, name='capture_feed'),
    path('personas/entrenar/', views.train_model_action_view, name='train_model'),
    
    # Rutas API AJAX
    path('ajax/get-latest-logs/', views.ajax_latest_logs, name='ajax_logs'),
    path('ajax/dashboard/', views.ajax_dashboard, name='ajax_dashboard'),
    ]