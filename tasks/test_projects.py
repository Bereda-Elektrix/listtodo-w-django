from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from tasks.models import Project

User = get_user_model()

class ProjectTests(TestCase):
    """
    Unit tests for Project model and related views.
    """
    def setUp(self):
        """
        Set up the test environment with two users.
        """
        self.user = User.objects.create_user(email='owner@example.com', password='password123')
        self.other_user = User.objects.create_user(email='stranger@example.com', password='password123')
        self.client.login(email='owner@example.com', password='password123')

    def test_create_project(self):
        """
        Test creating a new project via the view.
        """
        url = reverse('tasks:project_create')
        data = {
            'name': 'New Project', 
            'description': 'Testing projects',
            'priority': 2,
            'status': 'todo'
        }
        response = self.client.post(url, data)
        if response.status_code != 302:
            print(response.context['form'].errors)

        self.assertEqual(Project.objects.count(), 1)
        project = Project.objects.first()
        self.assertRedirects(response, reverse('tasks:project_detail', args=[project.id]))

    def test_project_list_view(self):
        """
        Test the project list view displays correctly.
        """
        p = Project.objects.create(name="My Project", created_by=self.user)
        p.members.add(self.user)
        Project.objects.create(name="Other Project", created_by=self.other_user)
        url = reverse('tasks:project_list')
        response = self.client.get(url)
    
        self.assertEqual(response.status_code, 200)
        
        project_list = response.context['projects']
        self.assertIn(p, project_list)
        self.assertEqual(len(project_list), 1)
        
    def test_delete_project_unauthorized(self):
        """
        Test that only the project creator can delete it.
        """
        other_project = Project.objects.create(name="Secret Project", created_by=self.other_user)
        url = reverse('tasks:project_delete', args=[other_project.id])
        
        get_response = self.client.get(url)
        self.assertEqual(get_response.status_code, 403)

        response = self.client.post(url)
        self.assertEqual(response.status_code, 403) 
        self.assertTrue(Project.objects.filter(id=other_project.id).exists())

    def test_member_can_access_project(self):
        """
        Test that a project member can access the project detail view.
        """
        project = Project.objects.create(name="Shared Project", created_by=self.other_user)
        project.members.add(self.user)
        url = reverse('tasks:project_list')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 200)
        self.assertIn(project, response.context['projects'])

        detail_url = reverse('tasks:project_detail', args=[project.id])
        detail_response = self.client.get(detail_url)
        self.assertEqual(detail_response.status_code, 200)
        self.assertContains(detail_response, "Shared Project")

    def test_add_member_via_view(self):
        """
        Test adding a member to a project via the view.
        """
        project = Project.objects.create(name="My Team Project", created_by=self.user)
        url = reverse('tasks:project_detail', args=[project.id])

        data = {'members': [self.other_user.id]}
        
        response = self.client.post(url, data)
        self.assertTrue(project.members.filter(id=self.other_user.id).exists())
        self.assertRedirects(response, url)

    def test_add_project_comment(self):
        """
        Test adding a comment to a project.
        """
        project = Project.objects.create(name="Comment Test", created_by=self.user)
        project.members.add(self.user)
        url = reverse('tasks:project_detail', args=[project.id])
        
        data = {
            '_type': 'project_comment',
            'content': 'This is a test comment'
        }
        response = self.client.post(url, data)
        
        self.assertEqual(project.comments.count(), 1)
        self.assertEqual(project.comments.first().content, 'This is a test comment')
        self.assertIn('section=comments', response.url)

    def test_project_detail_access_denied(self):
        """
        Test that non-members cannot access project details.
        """
        secret_project = Project.objects.create(name="Top Secret", created_by=self.other_user)
        url = reverse('tasks:project_detail', args=[secret_project.id])
        
        response = self.client.get(url)
        self.assertRedirects(response, reverse('tasks:project_list'))

    def test_project_list_aggregations(self):
        """
        Test task counters aggregation in project list view.
        """
        project = Project.objects.create(name="Agg Test", created_by=self.user)
        project.members.add(self.user)

        from tasks.models import Task
        Task.objects.create(title="Done Task", project=project, user=self.user, status="completed")
        Task.objects.create(title="Open 1", project=project, user=self.user, status="todo")
        Task.objects.create(title="Open 2", project=project, user=self.user, status="todo")

        response = self.client.get(reverse('tasks:project_list'))
        
        annotated_project = response.context['projects'].get(id=project.id)

        self.assertEqual(annotated_project.task_count, 3)
        self.assertEqual(annotated_project.open_count, 2)