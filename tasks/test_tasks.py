from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from tasks.models import Task, Project

User = get_user_model()

class TaskTests(TestCase):
    """
    Unit tests for Task model and related views.
    """
    def setUp(self):
        """
        Set up the test environment with two users.
        """
        self.user = User.objects.create_user(email='test2@example.com', password='password123')
        self.other_user = User.objects.create_user(email='adrian@example.com', password='password123')
        self.client.login(email='test2@example.com', password='password123')

    def test_delete_task(self):
        """
        Test that a user can delete their own task.
        """
        task = Task.objects.create(title="To Delete", user=self.user)
        url = reverse('tasks:delete', args=[task.id])
        self.client.post(url)
        self.assertFalse(Task.objects.filter(id=task.id).exists())

    def test_task_update_unauthorized_redirect(self):
        """
        Test that a user is redirected when trying to update another user's task.
        """
        other_task = Task.objects.create(title="Kan's Task", user=self.other_user)
        url = reverse('tasks:update', args=[other_task.id])
        response = self.client.get(url)
        self.assertRedirects(response, reverse('tasks:list'))

    def test_task_delete_permission_denied(self):
        """
        Test that a user receives a 403 Forbidden when trying to delete another user's task.
        """
        other_task = Task.objects.create(title="Kan's Private Task", user=self.other_user)
        url = reverse('tasks:delete', args=[other_task.id])
        
        response = self.client.post(url)
        self.assertEqual(response.status_code, 403)

    def test_project_list_task_counters(self):
        """
        Test that project list view correctly counts open and total tasks.
        """
        project = Project.objects.create(name="Counter Project", created_by=self.user)
        project.members.add(self.user)
        
        Task.objects.create(title="T1", project=project, user=self.user, status="todo")
        Task.objects.create(title="T2", project=project, user=self.user, status="todo")
        Task.objects.create(title="T3", project=project, user=self.user, status="completed")
        
        response = self.client.get(reverse('tasks:project_list'))
        p_from_context = [p for p in response.context['projects'] if p.id == project.id][0]
        
        self.assertEqual(p_from_context.task_count, 3)
        self.assertEqual(p_from_context.open_count, 2)