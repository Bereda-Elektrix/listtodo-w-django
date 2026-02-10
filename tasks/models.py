# tasks/models.py
from __future__ import annotations
from django.conf import settings
from django.db import models

from django.conf import settings
from django.db import models


class Project(models.Model):
    """
    Model representing a project which can contain multiple tasks and members.
    """
    STATUS_CHOICES = [
        ("todo", "To do"),
        ("in_progress", "In progress"),
        ("done", "Done"),
    ]

    PRIORITY = [(1, "Low"), (2, "Med"), (3, "High"), (4, "Urgent")]

    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    due_at = models.DateTimeField(null=True, blank=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="in_progress",
        verbose_name="Status:",
    )

    priority = models.IntegerField(choices=PRIORITY, default=2)
    done = models.BooleanField(default=False)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="created_projects",
    )

    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="projects",
        blank=True,
    )


    component = models.CharField(max_length=50, blank=True)
    sprint = models.PositiveIntegerField(null=True, blank=True)
    
    dependencies = models.ManyToManyField(
        "self",
        symmetrical=False,
        blank=True,
        related_name="blocked_projects",
        help_text="Projects that must be completed first."
    )



    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs) -> None:
        """
        Save the project instance.

        Automatically updates the 'done' status based on the 'status' field.
        """
        self.done = (self.status == "done")
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        """
        Return the string representation of the project.

        Returns:
            str: The name of the project.
        """
        return self.name



class Task(models.Model):
    """
    Model representing a task assigned to a user, optionally linked to a project.
    """
    PRIORITY = [(1, "Low"), (2, "Med"), (3, "High"), (4, "Urgent")]

    delete_on_completion = models.BooleanField(
        default=False, 
        help_text="Check this to permanently delete the task once it is marked as Done."
    )

    dependencies = models.ManyToManyField(
        'self',
        symmetrical=False,
        related_name='blocked_tasks', # This will help us keep track of tasks which need to be done in steps, eg. "Make Pancakes" must be done after finishing "Buy Milk", "Go To Shop" tasks. - JK
        blank=True,
        help_text="Tasks which must be done before starting this one."
    )
    @property
    def is_blocked(self) -> bool:
        """
        Check if the task is blocked by any incomplete dependencies.

        Returns:
            bool: True if the task has incomplete dependencies, False otherwise.
        """
        if not self.pk:
            return False
        return self.dependencies.filter(status__in=['todo', 'in_progress']).exists()
    def __str__(self) -> str:
        """
        Return the string representation of the task.

        Returns:
            str: The title of the task.
        """
        return self.title # Property is_blocked for all tasks. We won't be adding this to the STATUS_CHOICES to prevent manual error from users.

    SEVERITY = [
        ("low", "Low"),
        ("medium", "Medium"),
        ("high", "High"),
        ("critical", "Critical"),
    ]
    STATUS_CHOICES = [('todo', 'To do'), ('in_progress', 'In progress'), ('done', 'Done')]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    due_at = models.DateTimeField(null=True, blank=True)
    priority = models.IntegerField(choices=PRIORITY, default=2)


    component = models.CharField(max_length=50, blank=True)
    sprint = models.PositiveIntegerField(null=True, blank=True)
    severity = models.CharField(max_length=10, choices=SEVERITY, blank=True)
    # done = models.BooleanField(default=False)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='todo')
    position = models.IntegerField(default=0)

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


class TaskComment(models.Model):
    """
    Model representing a comment on a task.
    """
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    content = models.TextField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        """
        Return the string representation of the task comment.

        Returns:
            str: A formatted string including the author and the task.
        """
        return f"Comment by {self.author} on {self.task}"


class ProjectComment(models.Model):
    """
    Model representing a comment on a project.
    """
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    content = models.TextField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        """
        Return the string representation of the project comment.

        Returns:
            str: A formatted string including the author and the project.
        """
        return f"Comment by {self.author} on {self.project}"
