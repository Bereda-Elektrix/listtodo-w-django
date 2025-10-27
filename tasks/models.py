# tasks/models.py
from django.conf import settings
from django.db import models

class Project(models.Model):
    name = models.CharField(max_length=120)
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

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    due_at = models.DateTimeField(null=True, blank=True)
    priority = models.IntegerField(choices=PRIORITY, default=2)
    done = models.BooleanField(default=False)
    project = models.ForeignKey(
        Project, null=True, blank=True,
        on_delete=models.CASCADE, related_name="tasks"
    )
    assignees = models.ManyToManyField(
        settings.AUTH_USER_MODEL, blank=True, related_name="assigned_tasks"
    )

    class Meta:
        ordering = ["done", "-priority", "due_at"]

    def __str__(self):
        return self.title
