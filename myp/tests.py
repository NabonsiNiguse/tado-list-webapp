from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User
from .models import Task

class TaskTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='alice', password='pw12345678')

    def test_redirect_if_not_logged_in(self):
        response = self.client.get(reverse('task_list'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response['Location'])

    def test_create_task(self):
        self.client.login(username='alice', password='pw12345678')
        response = self.client.post(reverse('add_task'), {'title': 'Test', 'description': 'desc', 'complete': False})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Task.objects.filter(user=self.user).count(), 1)
