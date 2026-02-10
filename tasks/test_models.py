from django.test import TestCase
from django.contrib.auth import get_user_model
from tasks.models import Task, Project

User = get_user_model()

class TaskModelTests(TestCase):
    """
    Unit tests for Task model methods and properties.
    """
    def setUp(self):
        self.user = User.objects.create_user(email='test@example.com', password='password123')

    def test_is_blocked_property(self):
        """
        Test the is_blocked property logic.
        """
        task1 = Task.objects.create(title="Blocker", user=self.user, status="todo")
        task2 = Task.objects.create(title="Blocked", user=self.user, status="todo")
        
        # Initially not blocked
        self.assertFalse(task2.is_blocked)
        
        # Add dependency
        task2.dependencies.add(task1)
        self.assertTrue(task2.is_blocked)
        
        # Complete blocker
        task1.status = "done"
        task1.save()
        self.assertFalse(task2.is_blocked)

class ProjectModelTests(TestCase):
    """
    Unit tests for Project model methods.
    """
    def setUp(self):
        self.user = User.objects.create_user(email='test@example.com', password='password123')

    def test_save_updates_done_status(self):
        """
        Test that saving a project with status='done' sets done=True.
        """
        project = Project.objects.create(name="Test Project", created_by=self.user, status="todo")
        self.assertFalse(project.done)
        
        project.status = "done"
        project.save()
        self.assertTrue(project.done)
        
        project.status = "in_progress"
        project.save()
        self.assertFalse(project.done)
