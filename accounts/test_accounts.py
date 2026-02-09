from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.auth import get_user
User = get_user_model() 

class UserAuthTests(TestCase):
    """
    Unit tests for user authentication (signup, login, logout).
    """
    
    def test_signup_successful(self):
        """
        Test successful user signup via the form.
        """
        url = reverse('accounts:signup') 
        data = {
            'email': 'testuser@gmail.com',
            'password1': 'password123',
            'password2': 'password123',
            'website_url': '',
        }
        response = self.client.post(url, data, follow=True)
        user_exists = User.objects.filter(email='testuser@gmail.com').exists()
        if not user_exists and hasattr(response, 'context') and 'form' in response.context:
            print(f"Form Errors: {response.context['form'].errors}")
            
        self.assertTrue(user_exists)

    def test_login_successful(self):
        """
        Test successful user login.
        """
        email = 'testuser@gmail.com'
        password = 'password123'
        User.objects.create_user(email=email, password=password)
        
        url = reverse('accounts:login')
        data = {'username': email, 'password': password}
        response = self.client.post(url, data, follow=True)
        
        self.assertTrue(get_user(self.client).is_authenticated)
        self.assertEqual(response.status_code, 200)

    def test_logout_functionality(self):
        """
        Test user logout functionality.
        """
        email = 'testuser@gmail.com'
        password = 'password123'
        User.objects.create_user(email=email, password=password)
        self.client.login(email=email, password=password)
        
        response = self.client.get(reverse('accounts:logout_get'))
        self.assertRedirects(response, reverse('accounts:login'))
        self.assertFalse(get_user(self.client).is_authenticated)

    def test_login_invalid_password(self):
        """
        Test login failure with invalid password.
        """
        User.objects.create_user(email='wrong_pass@gmail.com', password='correct_password')
        url = reverse('accounts:login')
        data = {'username': 'wrong_pass@gmail.com', 'password': 'wrong_password'}
        
        self.client.post(url, data)
        self.assertFalse(get_user(self.client).is_authenticated)
    
    def test_signup_invalid_email(self):
        """
        Test signup failure with invalid email format.
        """
        url = reverse('accounts:signup')
        data = {
            'email': 'not-an-email@invalid-email.bla',
            'password1': 'password123',
            'password2': 'password123',
            'website_url': '',
        }
        response = self.client.post(url, data)
        errors = response.context['form'].errors.get('email')
        self.assertTrue(any("Invalid email:" in err for err in errors))

    def test_signup_xss_email(self):
        """
        Test that XSS attempts in email field are rejected.
        """
        data = {
            'email': '<script>alert("xss")</script>@gmail.com',
            'password1': 'password123',
            'password2': 'password123',
            'website_url': '',
        }
        response = self.client.post(reverse('accounts:signup'), data)
        
        self.assertFalse(User.objects.filter(email__contains='<script>').exists())
        self.assertEqual(response.status_code, 200) # Reject form when XSS attack is detected
        self.assertIn('email', response.context['form'].errors)