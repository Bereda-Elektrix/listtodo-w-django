# tasks/views.py
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.cache import never_cache
from django.db.models import Q
from django.http import HttpResponseForbidden

from .models import Task, Project
from .forms import PersonalTaskForm, ProjectTaskForm, ProjectForm, ProjectMembersForm


# ===== ZADANIA (lista: własne, przypisane, projektowe) =====
@login_required
def task_list(request):
    qs = (
        Task.objects.filter(
            Q(user=request.user) |
            Q(assignees=request.user) |
            Q(project__members=request.user)
        )
        .distinct()
        .order_by("done", "-priority", "due_at")
    )
    return render(request, "tasks/list.html", {"tasks": qs})


# ===== ZADANIA WŁASNE (bez projektu) =====

# tasks/views.py

@login_required
def task_create(request):
    if request.method == "POST":
        form = PersonalTaskForm(request.POST, request_user=request.user)
        if form.is_valid():
            t = form.save(commit=False)
            t.user = request.user
            t.project = None           # to jest zadanie prywatne
            t.save()
            form.save_m2m()            # zapis M2M (assignees gdy share_with_others=on)
            return redirect("tasks:list")
    else:
        form = PersonalTaskForm(request_user=request.user)

    return render(request, "tasks/form.html", {"form": form, "title": "Add personal task"})




# --- UPDATE (dobierz formę w zależności od typu zadania) ---
# tasks/views.py

@login_required
def task_update(request, pk):
    """Edycja zadania – dobiera odpowiedni formularz (personalny vs. projektowy)."""
    t = get_object_or_404(Task, pk=pk)

    # Dostęp: właściciel, przypisany, lub członek projektu (jeśli to zadanie projektowe)
    allowed = (
        t.user_id == request.user.id
        or t.assignees.filter(id=request.user.id).exists()
        or (t.project and t.project.members.filter(id=request.user.id).exists())
    )
    if not allowed:
        return redirect("tasks:list")

    # Dobór formularza
    if t.project:
        FormClass, form_kwargs = ProjectTaskForm, {"project": t.project}
    else:
        FormClass, form_kwargs = PersonalTaskForm, {"request_user": request.user}

    if request.method == "POST":
        form = FormClass(request.POST, instance=t, **form_kwargs)
        if form.is_valid():
            obj = form.save(commit=False)
            # Nie zmieniamy właściciela podczas edycji
            obj.user = t.user
            # Dla prywatnego pozostanie None; dla projektowego pozostanie t.project
            obj.project = t.project
            obj.save()
            form.save_m2m()
            return redirect("tasks:list")
    else:
        form = FormClass(instance=t, **form_kwargs)

    return render(request, "tasks/form.html", {"form": form, "title": "Edit task"})




@login_required
def task_delete(request, pk):
    """
    Usuwanie zadania – może to zrobić:
    - autor zadania (t.user),
    - albo owner projektu (t.project.created_by), jeśli zadanie jest projektowe.
    """
    t = get_object_or_404(Task.objects.select_related("project", "user"), pk=pk)

    allowed = (t.user_id == request.user.id) or (t.project and t.project.created_by_id == request.user.id)
    if not allowed:
        return HttpResponseForbidden("Nie masz uprawnień do usunięcia tego zadania.")

    if request.method == "POST":
        t.delete()
        return redirect("tasks:list")

    return render(request, "tasks/confirm_delete.html", {"task": t})


# ===== PROJEKTY =====
@never_cache
@login_required
def project_list(request):
    projects = (
        Project.objects.filter(members=request.user)
        | Project.objects.filter(created_by=request.user)
    ).distinct().order_by("-created_at")

    shared_tasks = (
        Task.objects.filter(Q(assignees=request.user) | Q(project__members=request.user))
        .select_related("project", "user")
        .prefetch_related("assignees")
        .order_by("done", "-priority", "due_at")
    )

    return render(
        request,
        "tasks/project_list.html",
        {"projects": projects, "shared_tasks": shared_tasks},
    )


@login_required
def project_create(request):
    if request.method == "POST":
        form = ProjectForm(request.POST)
        if form.is_valid():
            p = form.save(commit=False)
            p.created_by = request.user
            p.save()
            p.members.add(request.user)  # autor od razu członek
            return redirect("tasks:project_detail", pk=p.pk)
    else:
        form = ProjectForm()
    return render(request, "tasks/project_form.html", {"form": form, "title": "New project"})


# --- PROJECT DETAIL (inicjalizacja formularza członków – bez request_user) ---
@never_cache
@login_required
def project_detail(request, pk):
    p = get_object_or_404(Project, pk=pk)
    if not (p.members.filter(id=request.user.id).exists() or p.created_by_id == request.user.id):
        return redirect("tasks:project_list")

    tasks = p.tasks.all().order_by("done", "-priority", "due_at")

    if request.method == "POST":
        members_form = ProjectMembersForm(request.POST, project=p)  # ← uproszczone
        if members_form.is_valid():
            for u in members_form.cleaned_data["members"]:
                p.members.add(u)
            return redirect("tasks:project_detail", pk=p.pk)
    else:
        members_form = ProjectMembersForm(project=p)                # ← uproszczone

    return render(request, "tasks/project_detail.html",
                  {"project": p, "tasks": tasks, "members_form": members_form})



@login_required
def project_task_create(request, pk):
    """Dodawanie zadania w konkretnym projekcie (zadanie wspólne)."""
    p = get_object_or_404(Project, pk=pk)
    if not (p.members.filter(id=request.user.id).exists() or p.created_by_id == request.user.id):
        return redirect("tasks:project_list")

    if request.method == "POST":
        form = ProjectTaskForm(request.POST, project=p)
        if form.is_valid():
            t = form.save(commit=False)
            t.user = request.user          # autor zadania
            t.project = p                   # przypięcie do projektu
            t.save()
            form.save_m2m()                 # zapis assignees
            return redirect("tasks:project_detail", pk=p.pk)
    else:
        form = ProjectTaskForm(project=p)

    return render(request, "tasks/form.html", {"form": form, "title": f"New task in: {p.name}"})


@login_required
def project_update(request, pk):
    p = get_object_or_404(Project, pk=pk)
    if p.created_by_id != request.user.id:
        return HttpResponseForbidden("Tylko autor projektu może go edytować.")

    if request.method == "POST":
        form = ProjectForm(request.POST, instance=p)
        if form.is_valid():
            form.save()
            return redirect("tasks:project_detail", pk=p.pk)
    else:
        form = ProjectForm(instance=p)
    return render(request, "tasks/project_form.html", {"form": form, "title": f"Edit project: {p.name}"})


@login_required
def project_delete(request, pk):
    p = get_object_or_404(Project, pk=pk)
    if p.created_by_id != request.user.id:
        return HttpResponseForbidden("Tylko autor projektu może go usunąć.")

    if request.method == "POST":
        p.delete()
        return redirect("tasks:project_list")

    return render(request, "tasks/project_confirm_delete.html", {"project": p})
