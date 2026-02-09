from __future__ import annotations
from typing import List, Optional, Any
from django import forms
from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import validate_email
from django.core.exceptions import ValidationError

from .models import Task, Project
from .utils import send_notification

User = get_user_model()
DATETIME_INPUT_FORMAT = "%Y-%m-%dT%H:%M"


class PersonalTaskForm(forms.ModelForm):
    """
    Form for creating and updating personal tasks.
    """
    title = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={"placeholder": "Enter task title..."}),
    )
    description = forms.CharField(
        max_length=2000,
        widget=forms.Textarea(attrs={"rows": 8}),
        required=False,
    )
    sprint = forms.IntegerField(min_value=0, max_value=9999, required=False)
    component = forms.CharField(max_length=30, required=False)

    due_at = forms.DateTimeField(
        required=True,
        widget=forms.DateTimeInput(
            attrs={"type": "datetime-local", "class": "form-control"},
            format=DATETIME_INPUT_FORMAT,
        ),
        input_formats=[DATETIME_INPUT_FORMAT],
    )

    share_with_others = forms.BooleanField(required=False, label="Work on this task with others")

    delete_on_completion = forms.BooleanField(
        required=False,
        label="Delete once finished",
    )

    invite_emails = forms.CharField(
        required=False,
        label="Invite new users (emails)",
        widget=forms.TextInput(attrs={"placeholder": "friend@example.com"}),
    )

    current_assignees = forms.ModelMultipleChoiceField(
        queryset=User.objects.none(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label="Currently Assigned",
    )

    dependencies = forms.ModelMultipleChoiceField(
        queryset=Task.objects.none(),
        required=False,
        label="Depends on (Blocked by)",
        widget=forms.SelectMultiple(attrs={"size": 4, "class": "form-control select-multi"}),
        help_text="Hold Ctrl/Cmd to select multiple tasks.",
    )

    class Meta:
        model = Task
        fields = [
            "title",
            "description",
            "due_at",
            "component",
            "sprint",
            "priority",
            "status",
            "share_with_others",
            "current_assignees",
            "dependencies",
            "delete_on_completion",
        ]

    def __init__(self, *args, **kwargs) -> None:
        """
        Initialize the PersonalTaskForm.

        Args:
            *args: Variable length argument list.
            **kwargs: Arbitrary keyword arguments. Expects 'request_user' for context.
        """
        self.request_user = kwargs.pop("request_user", None)
        super().__init__(*args, **kwargs)

        if self.request_user:
            dep_qs = Task.objects.filter(
                models.Q(user=self.request_user) | models.Q(assignees=self.request_user)
            ).distinct()
            if self.instance and self.instance.pk:
                dep_qs = dep_qs.exclude(pk=self.instance.pk)
            self.fields["dependencies"].queryset = dep_qs

        if self.instance and self.instance.pk and self.request_user:
            assigned_others = self.instance.assignees.exclude(id=self.request_user.id)
            self.fields["current_assignees"].queryset = assigned_others
            self.fields["current_assignees"].initial = assigned_others
            if assigned_others.exists():
                self.fields["share_with_others"].initial = True
        else:
            self.fields["current_assignees"].queryset = User.objects.none()

    def clean_invite_emails(self) -> List[User]:
        """
        Validate and resolve email addresses to User objects.

        Returns:
            List[User]: A list of valid User objects corresponding to the provided emails.

        Raises:
            ValidationError: If any email is invalid or the user is not registered.
        """
        emails_raw = self.cleaned_data.get("invite_emails", "")
        if not emails_raw:
            return []
        email_list = list(set([e.strip().lower() for e in emails_raw.split(",") if e.strip()]))
        valid_users = []
        for email in email_list:
            try:
                validate_email(email)
                valid_users.append(User.objects.get(email=email))
            except (ValidationError, User.DoesNotExist):
                raise forms.ValidationError(f"User {email} is not registered.")
        return valid_users

    def clean_dependencies(self) -> Any:
        """
        Validate task dependencies to prevent circular references and self-dependency.

        Returns:
            Any: The cleaned dependencies queryset/list.

        Raises:
            ValidationError: If self-dependency or circular dependency is detected.
        """
        deps = self.cleaned_data.get("dependencies")
        if not deps:
            return deps

        if self.instance.pk and self.instance in deps:
            raise forms.ValidationError("A task cannot depend on itself.")

        for dep in deps:
            if dep.dependencies.filter(pk=self.instance.pk).exists():
                raise forms.ValidationError(
                    f"Circular dependency detected: {dep.title} already depends on this task."
                )
        return deps

    def clean_status(self) -> str:
        """
        Validate task status transitions.

        Returns:
            str: The cleaned status string.

        Raises:
            ValidationError: If the task is blocked but marked as done.
        """
        status = self.cleaned_data.get("status")
        if status == "done" and self.instance.pk and getattr(self.instance, "is_blocked", False):
            raise forms.ValidationError(
                "This task is blocked. Complete all 'Depends on' tasks before marking this as done."
            )
        return status

    def save(self, commit: bool = True) -> Optional[Task]:
        """
        Save the task and handle related m2m relationships (assignees, dependencies).

        Args:
            commit (bool): Whether to commit the changes to the database.

        Returns:
            Optional[Task]: The saved Task instance, or None if deleted upon completion.
        """
        inst = super().save(commit=False)

        if inst.status == "done" and inst.delete_on_completion:
            if inst.pk:
                inst.delete()
                return None

        def save_m2m_custom() -> None:
            old_assignees = set(inst.assignees.all())
            selected = set(self.cleaned_data.get("current_assignees", []))
            invited = set(self.cleaned_data.get("invite_emails", []))
            all_current = selected | invited

            if self.request_user:
                all_current.add(self.request_user)

            added = all_current - old_assignees
            removed = old_assignees - all_current
            still_assigned = all_current & old_assignees

            inst.assignees.set(list(all_current))

            new_dependencies = self.cleaned_data.get("dependencies")
            if new_dependencies is not None:
                inst.dependencies.set(new_dependencies)

            details = {
                "description": inst.description,
                "due_at": inst.due_at.strftime("%Y-%m-%d %H:%M") if inst.due_at else "Not set",
                "priority": inst.get_priority_display(),
            }

            for user in added:
                if user != self.request_user:
                    send_notification(
                        f"New Task: {inst.title}",
                        user.email,
                        "You have been assigned to a Task.",
                        inst.title,
                        details,
                    )

            for user in still_assigned:
                if user != self.request_user:
                    send_notification(
                        f"Task Updated: {inst.title}",
                        user.email,
                        "A task you are assigned to has been updated.",
                        inst.title,
                        details,
                    )

            for user in removed:
                if user != self.request_user:
                    send_notification(
                        f"Task Unassigned: {inst.title}",
                        user.email,
                        "You have been unassigned from a Task.",
                        inst.title,
                    )

        if commit:
            inst.save()
            save_m2m_custom()
            return inst

        self.save_m2m = save_m2m_custom
        return inst


class ProjectTaskForm(forms.ModelForm):
    """
    Form for creating and updating tasks within a project context.
    """
    due_at = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}),
        input_formats=[DATETIME_INPUT_FORMAT],
    )
    assignees = forms.ModelMultipleChoiceField(
        queryset=User.objects.none(),
        required=False,
        widget=forms.SelectMultiple(attrs={"size": 6, "class": "select-multi"}),
    )

    def __init__(self, *args, project=None, **kwargs) -> None:
        """
        Initialize the ProjectTaskForm.

        Args:
            *args: Variable length argument list.
            project (Optional[Project]): The project to which the task belongs.
            **kwargs: Arbitrary keyword arguments.
        """
        super().__init__(*args, **kwargs)
        if project:
            self.fields["assignees"].queryset = project.members.all()

    class Meta:
        model = Task
        fields = [
            "title",
            "description",
            "due_at",
            "component",
            "sprint",
            "priority",
            "status",
            "severity",
            "assignees",
            "dependencies",
            "delete_on_completion",
        ]


class ProjectForm(forms.ModelForm):
    """
    Form for creating and updating projects.
    """
    work_with_others = forms.BooleanField(required=False, label="Work on this project with others")

    due_at = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}),
        input_formats=[DATETIME_INPUT_FORMAT],
    )

    invite_emails = forms.CharField(
        required=False,
        label="Invite new users (emails)",
        widget=forms.TextInput(attrs={"placeholder": "friend@example.com"}),
    )

    current_members = forms.ModelMultipleChoiceField(
        queryset=User.objects.none(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label="Currently Assigned",
    )

    dependencies = forms.ModelMultipleChoiceField(
        queryset=Project.objects.none(),
        required=False,
        label="Depends on (Blocked by)",
        widget=forms.SelectMultiple(attrs={"size": 4, "class": "form-control select-multi"}),
        help_text="Hold Ctrl/Cmd to select multiple projects.",
    )

    class Meta:
        model = Project
        fields = [
            "name",
            "description",
            "due_at",
            "component",
            "sprint",
            "priority",
            "status",
            "done",
            "work_with_others",
            "current_members",
            "dependencies",
        ]

    def __init__(self, *args, **kwargs) -> None:
        """
        Initialize the ProjectForm.

        Args:
            *args: Variable length argument list.
            **kwargs: Arbitrary keyword arguments. Expects 'request_user'.
        """
        self.request_user = kwargs.pop("request_user", None)
        super().__init__(*args, **kwargs)

        if self.instance and self.instance.pk and self.request_user:
            assigned_others = self.instance.members.exclude(id=self.request_user.id)
            self.fields["current_members"].queryset = assigned_others
            self.fields["current_members"].initial = assigned_others
        else:
            self.fields["current_members"].queryset = User.objects.none()

        if self.request_user:
            dep_qs = Project.objects.filter(
                models.Q(members=self.request_user) | models.Q(created_by=self.request_user)
            ).distinct()
            if self.instance and self.instance.pk:
                dep_qs = dep_qs.exclude(pk=self.instance.pk)
            self.fields["dependencies"].queryset = dep_qs

    def clean_invite_emails(self) -> List[User]:
        """
        Validate and resolve email addresses to User objects.

        Returns:
            List[User]: A list of valid User objects.

        Raises:
            ValidationError: If any email is invalid or the user is not registered.
        """
        emails_raw = self.cleaned_data.get("invite_emails", "")
        if not emails_raw:
            return []
        email_list = list(set([e.strip().lower() for e in emails_raw.split(",") if e.strip()]))
        valid_users = []
        for email in email_list:
            try:
                validate_email(email)
                valid_users.append(User.objects.get(email=email))
            except (ValidationError, User.DoesNotExist):
                raise forms.ValidationError(f"Invalid email: {email}")
        return valid_users

    def clean_dependencies(self) -> Any:
        """
        Validate project dependencies to prevent circular references and self-dependency.

        Returns:
            Any: The cleaned dependencies queryset/list.

        Raises:
            ValidationError: If self-dependency or circular dependency is detected.
        """
        deps = self.cleaned_data.get("dependencies")
        if not deps:
            return deps

        if self.instance.pk and self.instance in deps:
            raise forms.ValidationError("A project cannot depend on itself.")

        for dep in deps:
            if dep.dependencies.filter(pk=self.instance.pk).exists():
                raise forms.ValidationError(
                    f"Circular dependency detected: {dep.name} already depends on this project."
                )
        return deps

    def save(self, commit: bool = True) -> Project:
        """
        Save the project and handle related m2m relationships.

        Args:
            commit (bool): Whether to commit the changes to the database.

        Returns:
            Project: The saved Project instance.
        """
        inst = super().save(commit=False)

        def save_m2m_custom() -> None:
            old_members = set(inst.members.all())
            selected = set(self.cleaned_data.get("current_members", []))
            invited = set(self.cleaned_data.get("invite_emails", []))
            all_to_assign = selected | invited

            if self.request_user:
                all_to_assign.add(self.request_user)

            added = all_to_assign - old_members
            removed = old_members - all_to_assign

            inst.work_with_others = self.cleaned_data.get("work_with_others") or len(all_to_assign) > 1
            inst.members.set(list(all_to_assign))
            inst.dependencies.set(self.cleaned_data.get("dependencies", []))

            for user in added:
                if user != self.request_user:
                    send_notification(
                        f"Added to Project: {inst.name}",
                        user.email,
                        "You have been assigned to a Project.",
                        inst.name,
                    )

            for user in removed:
                if user != self.request_user:
                    send_notification(
                        f"Removed: {inst.name}",
                        user.email,
                        "You have been unassigned from a Project.",
                        inst.name,
                    )

        if commit:
            inst.save()
            save_m2m_custom()
            return inst

        self.save_m2m = save_m2m_custom
        return inst


class ProjectMembersForm(forms.ModelForm):
    """
    Form for managing project members.
    """
    members = forms.ModelMultipleChoiceField(
        queryset=User.objects.none(),
        required=True,
        widget=forms.SelectMultiple(attrs={"size": 8, "class": "select-multi"}),
    )

    def __init__(self, *a, project: Optional[Project] = None, **kw) -> None:
        """
        Initialize the ProjectMembersForm.

        Args:
            *a: Variable length argument list.
            project (Optional[Project]): The project whose members are being managed.
            **kw: Arbitrary keyword arguments.
        """
        kw.pop("request_user", None)
        super().__init__(*a, **kw)
        self.fields["members"].queryset = (
            User.objects.none()
            if project is None
            else User.objects.exclude(id__in=project.members.values_list("id", flat=True))
        )

    class Meta:
        model = Project
        fields = ["members"]


class TaskCommentForm(forms.Form):
    """
    Form for adding comments to a task.
    """
    content = forms.CharField(label="Comment", max_length=200, widget=forms.Textarea(attrs={"rows": 3}))


class ProjectCommentForm(forms.Form):
    """
    Form for adding comments to a project.
    """
    content = forms.CharField(label="Comment", max_length=200, widget=forms.Textarea(attrs={"rows": 3}))
