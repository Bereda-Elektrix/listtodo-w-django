from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User

class UserAuthTests(TestCase):
    def test_signup_successful(self):
        url = reverse('accounts:signup') 
        data = {
            'username': 'new_user',
            'password1': 'securepassword123',
            'password2': 'securepassword123'
        }
        response = self.client.post(url, data)
        self.assertRedirects(response, reverse('tasks:list'))
        self.assertTrue(User.objects.filter(username='new_user').exists())

    def test_logout_functionality(self):
        User.objects.create_user(username='testuser', password='password123')
        self.client.login(username='testuser', password='password123')
        
        response = self.client.get(reverse('accounts:logout_get'))
        self.assertRedirects(response, reverse('accounts:login'))
        from django.contrib.auth import get_user
        self.assertFalse(get_user(self.client).is_authenticated)