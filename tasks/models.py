# tasks/models.py
from django.conf import settings
from django.db import models

class Project(models.Model):
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    due_at = models.DateTimeField(null=True, blank=True)
    PRIORITY = [(1, "Low"), (2, "Med"), (3, "High"), (4, "Urgent")]
    priority = models.IntegerField(choices=PRIORITY, default=2)
    done = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="created_projects"
    )
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="projects",
        blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class Task(models.Model):
    PRIORITY = [(1, "Low"), (2, "Med"), (3, "High"), (4, "Urgent")]
<<<<<<< HEAD
    SEVERITY = [
        ("low", "Low"),
        ("medium", "Medium"),
        ("high", "High"),
        ("critical", "Critical"),
    ]
=======
    STATUS_CHOICES = [('todo', 'To do'), ('in_progress', 'In progress'), ('done', 'Done'), ]
>>>>>>> 76acd8e (Poprawiono filtr statusu zadań ('To do', 'In progress', 'Done') i dodany filtr najbliższych zadań (7, 14 dni))

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    due_at = models.DateTimeField(null=True, blank=True)
    priority = models.IntegerField(choices=PRIORITY, default=2)
<<<<<<< HEAD
    done = models.BooleanField(default=False)
    # Nowe pola do filtrowania
    component = models.CharField(max_length=50, blank=True)
    sprint = models.PositiveIntegerField(null=True, blank=True)
    severity = models.CharField(max_length=10, choices=SEVERITY, blank=True)
=======
    # done = models.BooleanField(default=False)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='todo')

>>>>>>> 76acd8e (Poprawiono filtr statusu zadań ('To do', 'In progress', 'Done') i dodany filtr najbliższych zadań (7, 14 dni))
    project = models.ForeignKey(
        Project, null=True, blank=True,
        on_delete=models.CASCADE, related_name="tasks"
    )
    assignees = models.ManyToManyField(
        settings.AUTH_USER_MODEL, blank=True, related_name="assigned_tasks"
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["status", "-priority", "due_at"]

    def __str__(self):
        return self.title


<<<<<<< HEAD
class TaskComment(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Comment by {self.author} on {self.task}"


class ProjectComment(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Comment by {self.author} on {self.project}"
=======
>>>>>>> 76acd8e (Poprawiono filtr statusu zadań ('To do', 'In progress', 'Done') i dodany filtr najbliższych zadań (7, 14 dni))
