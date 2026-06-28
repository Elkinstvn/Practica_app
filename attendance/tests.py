from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from attendance.models import Persona, Asistencia
import datetime

class BiometricAttendanceTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.persona = Persona.objects.create(
            cedula="1726485930",
            nombres="Juan Carlos",
            apellidos="Pérez Armijos"
        )
        
    def test_persona_creation(self):
        """Verify that a Persona model can be created and has correct string representation"""
        self.assertEqual(str(self.persona), "Pérez Armijos Juan Carlos (1726485930)")
        self.assertEqual(Persona.objects.count(), 1)

    def test_asistencia_creation(self):
        """Verify Asistencia creation and its unique_together constraint"""
        hoy = timezone.now().date()
        asistencia = Asistencia.objects.create(
            persona=self.persona,
            fecha=hoy,
            hora=timezone.now().time(),
            estado='Presente'
        )
        self.assertEqual(Asistencia.objects.count(), 1)
        self.assertEqual(str(asistencia), f"1726485930 - {asistencia.fecha} (Ingreso: {asistencia.hora} | Salida: —) - Presente")

        # Test setting exit time
        asistencia.hora_salida = timezone.now().time()
        asistencia.save()
        salida_str = asistencia.hora_salida.strftime("%H:%M:%S")
        self.assertEqual(str(asistencia), f"1726485930 - {asistencia.fecha} (Ingreso: {asistencia.hora} | Salida: {salida_str}) - Presente")

        # Unique together verification: trying to register another attendance on the same day for the same person
        from django.db import IntegrityError
        with self.assertRaises(IntegrityError):
            Asistencia.objects.create(
                persona=self.persona,
                fecha=hoy,
                hora=timezone.now().time(),
                estado='Atraso'
            )

    def test_dashboard_view(self):
        """Test that the dashboard renders correctly and provides proper context"""
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'dashboard.html')
        self.assertIn('total_personas', response.context)
        self.assertIn('asistencias_hoy_count', response.context)
        self.assertIn('total_asistencias', response.context)
        self.assertIn('ultimas_asistencias', response.context)
        self.assertIn('dias_labels', response.context)
        self.assertIn('conteos_dias', response.context)

    def test_persona_list_view(self):
        """Test listing personas"""
        response = self.client.get(reverse('persona_list'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'personas/list.html')
        self.assertContains(response, self.persona.nombres)

    def test_persona_create_view_get(self):
        """Test GET request to create persona page"""
        response = self.client.get(reverse('persona_create'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'personas/create.html')

    def test_persona_create_view_post(self):
        """Test POST request to create a persona"""
        post_data = {
            'cedula': '0987654321',
            'nombres': 'María José',
            'apellidos': 'Gómez Castro',
        }
        response = self.client.post(reverse('persona_create'), data=post_data)
        self.assertEqual(response.status_code, 302)  # Redirects after successful creation
        self.assertTrue(Persona.objects.filter(cedula='0987654321').exists())

    def test_persona_delete_view(self):
        """Test deleting a persona"""
        # GET confirm delete page
        response = self.client.get(reverse('persona_delete', args=[self.persona.id]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'personas/delete_confirm.html')

        # POST to delete
        response = self.client.post(reverse('persona_delete', args=[self.persona.id]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Persona.objects.filter(id=self.persona.id).exists())

    def test_asistencia_list_view(self):
        """Test listing asistencias"""
        response = self.client.get(reverse('asistencia_list'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'asistencias/list.html')

    def test_ajax_logs_and_dashboard_data(self):
        """Test AJAX endpoints"""
        # Logs endpoint
        response = self.client.get(reverse('ajax_logs'))
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content, {'logs': []})

        # Dashboard data endpoint
        response = self.client.get(reverse('ajax_dashboard'))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('asistencias_hoy_count', data)
        self.assertIn('ultimas_asistencias', data)

    def test_train_model_action_empty_dataset(self):
        """Test train model redirection and error handling on empty dataset"""
        response = self.client.get(reverse('train_model'))
        self.assertEqual(response.status_code, 302)  # Redirects to persona_list with message

