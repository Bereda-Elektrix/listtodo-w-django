from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from tasks.models import Task, Project
from tasks.forms import PersonalTaskForm, ProjectForm

User = get_user_model()

class PersonalTaskFormTests(TestCase):
    """
    Unit tests for PersonalTaskForm validation and saving.
    """
    def setUp(self):
        """
        Set up test users.
        """
        self.user = User.objects.create_user(email='test@example.com', password='password123')
        self.other_user = User.objects.create_user(email='other@example.com', password='password123')

    def test_valid_form(self):
        """
        Test that the form is valid with correct data.
        """
        data = {
            'title': 'Test Task',
            'due_at': timezone.now().strftime("%Y-%m-%dT%H:%M"),
            'status': 'todo',
            'priority': 2
        }
        form = PersonalTaskForm(data=data, request_user=self.user)
        self.assertTrue(form.is_valid())

    def test_invite_invalid_email(self):
        """
        Test that providing an unregistered email in invite_emails raises validation error.
        """
        data = {
            'title': 'Invite Task',
            'due_at': timezone.now().strftime("%Y-%m-%dT%H:%M"),
            'invite_emails': 'fake@example.com'
        }
        form = PersonalTaskForm(data=data, request_user=self.user)
        self.assertFalse(form.is_valid())
        self.assertIn("is not registered", str(form.errors['invite_emails']))

    def test_circular_dependency(self):
        """
        Test that circular dependencies are detected.
        """
        task1 = Task.objects.create(title="Task 1", user=self.user, status="todo")
        task2 = Task.objects.create(title="Task 2", user=self.user, status="todo")
        
        # Task 2 depends on Task 1
        task2.dependencies.add(task1)
        
        # Now try to make Task 1 depend on Task 2 via form
        data = {
            'title': 'Task 1 Updated',
            'due_at': timezone.now().strftime("%Y-%m-%dT%H:%M"),
            'dependencies': [task2.id]
        }
        form = PersonalTaskForm(data=data, instance=task1, request_user=self.user)
        self.assertFalse(form.is_valid())
        self.assertIn("Circular dependency detected", str(form.errors['dependencies']))

    def test_blocked_task_cannot_be_done(self):
        """
        Test that a task cannot be marked as 'done' if it is blocked.
        """
        blocker = Task.objects.create(title="Blocker", user=self.user, status="todo")
        task = Task.objects.create(title="Blocked Task", user=self.user, status="todo")
        task.dependencies.add(blocker)
        
        data = {
            'title': 'Blocked Task',
            'due_at': timezone.now().strftime("%Y-%m-%dT%H:%M"),
            'status': 'done',
            'dependencies': [blocker.id]
        }
        form = PersonalTaskForm(data=data, instance=task, request_user=self.user)
        self.assertFalse(form.is_valid())
        self.assertIn("This task is blocked", str(form.errors['status']))

class ProjectFormTests(TestCase):
    """
    Unit tests for ProjectForm validation.
    """
    def setUp(self):
        self.user = User.objects.create_user(email='owner@example.com', password='password123')

    def test_project_self_dependency(self):
        """
        Test that a project cannot depend on itself.
        """
        project = Project.objects.create(name="P1", created_by=self.user)
        data = {
            'name': 'P1',
            'dependencies': [project.id]
        }
        form = ProjectForm(data=data, instance=project, request_user=self.user)
        
        # We need to include the project in the queryset to bypass the "invalid choice" error
        # and trigger the specific "cannot depend on itself" validation error.
        # By default, __init__ excludes self from the queryset.
        form.fields['dependencies'].queryset = Project.objects.all()
        
        self.assertFalse(form.is_valid())
        self.assertIn("cannot depend on itself", str(form.errors['dependencies']))
