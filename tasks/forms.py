# tasks/forms.py
from django import forms
from django.contrib.auth import get_user_model
from .models import Task, Project

User = get_user_model()
DATETIME_INPUT_FORMAT = "%Y-%m-%dT%H:%M"

class PersonalTaskForm(forms.ModelForm):
    due_at = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}),
        input_formats=[DATETIME_INPUT_FORMAT],
    )
    # NOWE: przełącznik współdzielenia
    share_with_others = forms.BooleanField(required=False, label="Work on this task with others")
    # Checkboxy dla współwykonawców
    assignees = forms.ModelMultipleChoiceField(
        queryset=User.objects.none(),
        required=False,
        widget=forms.SelectMultiple(attrs={"size": 6, "class": "select-multi"}),
        label="Assignees"
    )

    def __init__(self, *args, **kwargs):
        request_user = kwargs.pop("request_user", None)
        super().__init__(*args, **kwargs)

        qs = User.objects.all()
        if request_user is not None:
            qs = qs.exclude(id=request_user.id)   # nie wybieramy samego siebie
        self.fields["assignees"].queryset = qs

        # ustaw stan checkboxa wg istniejących przypisań
        inst = self.instance if getattr(self, "instance", None) and self.instance.pk else None
        if inst and inst.assignees.exists():
            self.fields["share_with_others"].initial = True

    def clean(self):
        data = super().clean()
        if not data.get("share_with_others"):
            # jeśli nie współdzielimy – czyścimy wybory
            data["assignees"] = []
        return data

    def save(self, commit=True):
        inst = super().save(commit=False)
        inst.project = None
        if commit:
            inst.save()
            if self.cleaned_data.get("share_with_others") and self.cleaned_data.get("assignees"):
                self.save_m2m()
            else:
                inst.assignees.set([])
        return inst

    def cleaned_state_allows_assignees(self) -> bool:
        return bool(self.cleaned_data.get("share_with_others")) and bool(self.cleaned_data.get("assignees"))

    class Meta:
        model = Task
        # UWAGA: bez pola 'project'
<<<<<<< HEAD
        fields = [
            "title", "description", "due_at", "priority", "done",
            "component", "sprint", "severity",
            "share_with_others", "assignees"
        ]
        labels = {
            "component": "Component",
            "sprint": "Sprint",
            "severity": "Priority",
        }
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
        }
=======
        fields = ["title", "description", "due_at", "priority", "status",
                  "share_with_others", "assignees"]
>>>>>>> 76acd8e (Poprawiono filtr statusu zadań ('To do', 'In progress', 'Done') i dodany filtr najbliższych zadań (7, 14 dni))


class ProjectTaskForm(forms.ModelForm):
    due_at = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}),
        input_formats=[DATETIME_INPUT_FORMAT],
    )
    share_with_others = forms.BooleanField(required=False, label="Work on this task with others")
    assignees = forms.ModelMultipleChoiceField(
        queryset=User.objects.none(),
        required=False,
        widget=forms.SelectMultiple(attrs={"size": 6, "class": "select-multi"}),
        label="Assignees"
    )

    def __init__(self, *args, project: Project | None = None, **kwargs):
        kwargs.pop("request_user", None)  # niepotrzebne tu
        super().__init__(*args, **kwargs)
        self.fields["assignees"].queryset = User.objects.all()
        inst = self.instance if getattr(self, "instance", None) and self.instance.pk else None
        if inst and inst.assignees.exists():
            self.fields["share_with_others"].initial = True

    def clean(self):
        data = super().clean()
        if not data.get("share_with_others"):
            data["assignees"] = []
        return data

    def cleaned_state_allows_assignees(self) -> bool:
        return bool(self.cleaned_data.get("share_with_others")) and bool(self.cleaned_data.get("assignees"))

    class Meta:
        model = Task
<<<<<<< HEAD
        fields = [
            "title", "description", "due_at", "priority", "done",
            "component", "sprint", "severity",
            "assignees"
        ]
        labels = {
            "component": "Component",
            "sprint": "Sprint",
            "severity": "Priority",
        }
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
        }
=======
        fields = ["title", "description", "due_at", "priority", "status", "assignees"]
>>>>>>> 76acd8e (Poprawiono filtr statusu zadań ('To do', 'In progress', 'Done') i dodany filtr najbliższych zadań (7, 14 dni))


class ProjectForm(forms.ModelForm):
    work_with_others = forms.BooleanField(required=False, label="Work on this project with others")
    due_at = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}),
        input_formats=[DATETIME_INPUT_FORMAT],
    )
    members = forms.ModelMultipleChoiceField(
        queryset=User.objects.all(),
        required=False,
        widget=forms.SelectMultiple(attrs={"size": 8, "class": "select-multi"}),
        label="Members"
    )
    def __init__(self, *a, **kw):
        kw.pop("request_user", None)
        super().__init__(*a, **kw)
        inst = self.instance if getattr(self, "instance", None) and self.instance.pk else None
        if inst and inst.members.exists():
            self.fields["work_with_others"].initial = True
    class Meta:
        model = Project
        fields = ["name", "description", "due_at", "priority", "done", "members"]
        labels = {
            "name": "Title",
            "description": "Description",
            "due_at": "Due at",
            "priority": "Priority",
            "done": "Done",
        }
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
        }

    def clean(self):
        data = super().clean()
        if not data.get("work_with_others"):
            data["members"] = []
        return data


class ProjectMembersForm(forms.ModelForm):
    members = forms.ModelMultipleChoiceField(
        queryset=User.objects.none(),
        required=True,
        widget=forms.SelectMultiple(attrs={"size": 8, "class": "select-multi"}),
    )
    def __init__(self, *a, project: Project | None = None, **kw):
        kw.pop("request_user", None)
        super().__init__(*a, **kw)
        self.fields["members"].queryset = (
            User.objects.none() if project is None
            else User.objects.exclude(id__in=project.members.values_list("id", flat=True))
        )
    class Meta:
        model = Project
        fields = ["members"]


# --- Comments ---
class TaskCommentForm(forms.Form):
    content = forms.CharField(label="Comment", widget=forms.Textarea(attrs={"rows": 3}))


class ProjectCommentForm(forms.Form):
    content = forms.CharField(label="Comment", widget=forms.Textarea(attrs={"rows": 3}))
