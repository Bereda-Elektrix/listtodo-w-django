# tasks/views.py
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.cache import never_cache
from django.db.models import Q, Case, When, IntegerField, F, Max, Count, Sum
from django.http import HttpResponseForbidden
from django.utils import timezone
import csv
import io
from django.utils.dateparse import parse_datetime
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from .models import Task, Project, TaskComment, ProjectComment
from .forms import PersonalTaskForm, ProjectTaskForm, ProjectForm, ProjectMembersForm, TaskCommentForm, ProjectCommentForm
import json
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.utils import timezone
import calendar
from datetime import date
from datetime import datetime
from django.contrib.auth import get_user_model
from django.http import JsonResponse, HttpResponseBadRequest
from django.urls import reverse
User = get_user_model()
# ===== ZADANIA (lista: własne, przypisane, projektowe) =====
@login_required
def task_list(request):
    qs = Task.objects.filter(
        Q(user=request.user) |
        Q(assignees=request.user) |
        Q(project__members=request.user)
    ).prefetch_related('assignees', 'project').distinct()

    q = request.GET.get("q", "").strip()
    component = request.GET.get("component", "").strip()
    sprint = request.GET.get("sprint", "").strip()
    priority_filter = request.GET.get("priority", "0").strip()
    
    private_flag = request.GET.get("private") == "1"
    group_flag = request.GET.get("group") == "1"
    # finished_flag = request.GET.get("finished") == "1"

    status_filter = request.GET.get("status", "all")
    show_done = request.GET.get("show_done") == "1"
    due_filter = request.GET.get("due")

    qs = Task.objects.filter(
        Q(user=request.user) |
        Q(assignees=request.user) |
        Q(project__members=request.user)
    ).prefetch_related('assignees', 'project').distinct()

    done_qs = qs.filter(status="done")
    if not show_done:
        qs = qs.exclude(status="done")

    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q))
    if component:
        qs = qs.filter(component__iexact=component)
    if sprint and sprint.isdigit():
        qs = qs.filter(sprint=int(sprint))
    
    if priority_filter and priority_filter.isdigit() and priority_filter != "0":
        qs = qs.filter(priority=int(priority_filter))

    # if finished_flag:
    #     qs = qs.filter(status="done")
    if private_flag:
        qs = qs.filter(project__isnull=True).annotate(num_assignees=Count('assignees')).filter(num_assignees=0)
    if group_flag:
        qs = qs.filter(Q(project__isnull=False) | Q(assignees__isnull=False))



    if status_filter == "todo":
        qs = qs.filter(status="todo")
    elif status_filter == "in_progress":
        qs = qs.filter(status="in_progress")
    elif status_filter == "all":
        qs = qs.filter(status__in=["todo", "in_progress"])

    if due_filter and due_filter.isdigit():
        days = int(due_filter)
        today = timezone.localdate()
        qs = qs.filter(
            due_at__date__gte=today,
            due_at__date__lte=today + timezone.timedelta(days=days)
        )

    qs = qs.order_by("status", "due_at", "-priority")

    components = Task.objects.filter(
        Q(user=request.user) | Q(assignees=request.user) | Q(project__members=request.user)
    ).exclude(component="").values_list("component", flat=True).distinct().order_by("component")

    priority_map = [
        (4, 'Urgent'),
        (3, 'High'),
        (2, 'Med'), 
        (1, 'Low'),
        (0, 'All')
    ]
    
    priority_sections = []
    for val, label in priority_map:
        if val == 0:
            group = qs
        else:
            group = qs.filter(priority=val)
        priority_sections.append((label, group))

    base_done = Task.objects.filter(
    Q(user=request.user) | Q(assignees=request.user),
    status="done",
    sprint__isnull=False
)

    sprints_breakdown = list(
    base_done.values("sprint")
    .annotate(done_tasks=Count("id"))
    .order_by("-sprint")
)

    done_total = base_done.count()
    sprints_done = len(sprints_breakdown)

    max_done = max([r["done_tasks"] for r in sprints_breakdown], default=1)
    for r in sprints_breakdown:
        r["pct"] = min(100, int(round(r["done_tasks"] * 100 / max_done)))





    return render(request, "tasks/list.html", {
        "priority_sections": priority_sections,
        "priorities": Task.PRIORITY,
        "components": components,
        "done_total": done_total,
        "sprints_done": sprints_done,
        "sprints_breakdown": sprints_breakdown,
        "filters": {
            "q": q,
            "component": component,
            "sprint": sprint,
            "priority": priority_filter,
            "private": private_flag,
            "group": group_flag,
            "status": status_filter,
            "done_tasks": done_qs,
            "show_done": show_done,
            "due": due_filter,
            # "finished": finished_flag,
        }
    })



@login_required
def calendar_view(request):
    today = timezone.localdate()
    try:
        month = int(request.GET.get("month", today.month))
        year = int(request.GET.get("year", today.year))
    except Exception:
        month = today.month
        year = today.year
    if month < 1 or month > 12:
        month = today.month
    if year < 1970 or year > 2100:
        year = today.year
    cal = calendar.Calendar(firstweekday=0)
    month_days = cal.monthdayscalendar(year, month)
    qs = (
        Task.objects.filter(
            Q(due_at__year=year),
            Q(due_at__month=month),
        ).filter(
            Q(user=request.user) | Q(assignees=request.user)
        )
    )
    projects_qs = (
        Project.objects.filter(
            Q(due_at__year=year),
            Q(due_at__month=month),
        ).filter(
            Q(members=request.user) | Q(created_by=request.user)
        ).distinct()
    )
    by_day = {}
    for t in qs.order_by("-priority", "due_at"):
        if t.due_at:
            d = t.due_at.date()
            by_day.setdefault(d, {"tasks": [], "projects": []})
            by_day[d]["tasks"].append(t)
    for p in projects_qs.order_by("-priority", "due_at"):
        if p.due_at:
            d = p.due_at.date()
            by_day.setdefault(d, {"tasks": [], "projects": []})
            by_day[d]["projects"].append(p)
    weeks = []
    for week in month_days:
        row = []
        for d in week:
            if d == 0:
                row.append(None)
            else:
                dt = date(year, month, d)
                tasks_list = by_day.get(dt, {"tasks": [], "projects": []}).get("tasks", [])
                projects_list = by_day.get(dt, {"tasks": [], "projects": []}).get("projects", [])
                row.append({
                    "date": dt,
                    "is_today": dt == today,
                    "tasks": tasks_list,
                    "projects": projects_list,
                    "count": len(tasks_list) + len(projects_list),
                })
        weeks.append(row)
    current = datetime(year, month, 1)
    prev_month_dt = (current.replace(day=1) - timezone.timedelta(days=1)).replace(day=1)
    next_month_day = calendar.monthrange(year, month)[1]
    next_month_dt = (current.replace(day=next_month_day) + timezone.timedelta(days=1)).replace(day=1)
    prev_year_dt = datetime(year - 1, month, 1)
    next_year_dt = datetime(year + 1, month, 1)
    month_start_iso = current.strftime("%Y-%m-%d")
    return render(
        request,
        "tasks/calendar.html",
        {
            "weeks": weeks,
            "month_label": datetime(year, month, 1).strftime("%B %Y"),
            "month": month,
            "year": year,
            "prev_month": prev_month_dt.month,
            "prev_year": prev_month_dt.year,
            "next_month": next_month_dt.month,
            "next_year": next_month_dt.year,
            "prev_year_jump": prev_year_dt.year,
            "next_year_jump": next_year_dt.year,
            "today": today,
            "month_start": month_start_iso,
        },
    )

@login_required
def calendar_week(request):
    today = timezone.localdate()
    start_str = request.GET.get("start")
    try:
        if start_str:
            start = datetime.strptime(start_str, "%Y-%m-%d").date()
        else:
            start = today
    except Exception:
        start = today
    # normalize to Monday
    start = start - timezone.timedelta(days=start.weekday())
    days = [start + timezone.timedelta(days=i) for i in range(7)]
    tasks_qs = Task.objects.filter(
        Q(due_at__date__gte=days[0]),
        Q(due_at__date__lte=days[-1]),
    ).filter(
        Q(user=request.user) | Q(assignees=request.user)
    ).order_by("-priority", "due_at")
    projects_qs = Project.objects.filter(
        Q(due_at__date__gte=days[0]),
        Q(due_at__date__lte=days[-1]),
    ).filter(
        Q(members=request.user) | Q(created_by=request.user)
    ).distinct().order_by("-priority", "due_at")
    by_day = {d: {"tasks": [], "projects": []} for d in days}
    for t in tasks_qs:
        d = t.due_at.date()
        by_day.setdefault(d, {"tasks": [], "projects": []})
        by_day[d]["tasks"].append(t)
    for p in projects_qs:
        d = p.due_at.date()
        by_day.setdefault(d, {"tasks": [], "projects": []})
        by_day[d]["projects"].append(p)
    weeks_single = [ [ {"date": d, "is_today": d == today, "tasks": by_day[d]["tasks"], "projects": by_day[d]["projects"], "count": len(by_day[d]["tasks"]) + len(by_day[d]["projects"])} for d in days ] ]
    return render(
        request,
        "tasks/calendar_week.html",
        {
            "weeks": weeks_single,
            "month_label": f"Week of {start.strftime('%d %B %Y')}",
            "month": start.month,
            "year": start.year,
            "today": today,
            "week_start": start.strftime("%Y-%m-%d"),
            "prev_week_start": (start - timezone.timedelta(days=7)).strftime("%Y-%m-%d"),
            "next_week_start": (start + timezone.timedelta(days=7)).strftime("%Y-%m-%d"),
        },
    )

# ===== ZADANIA WŁASNE (bez projektu) =====

# tasks/views.py

@login_required
def task_create(request):
    if request.method == "POST":
        form = PersonalTaskForm(request.POST, request_user=request.user)
        if form.is_valid():
            task = form.save(commit=False)
            task.user = request.user 
            task.save() 
            form.save_m2m() 
            
            return redirect(f"{reverse('tasks:list')}?view=content")
    else:
        form = PersonalTaskForm(request_user=request.user)

    cancel_url = f"{reverse('tasks:list')}?view=content"
    return render(request, "tasks/form.html", {
        "form": form, 
        "title": "Add task", 
        "cancel_url": cancel_url
    })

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
            if t.project and form.cleaned_state_allows_assignees():
                for u in form.cleaned_data.get("assignees", []):
                    t.project.members.add(u)
            # Po edycji wróć do listy zadań (widok treści)
            return redirect(f"{reverse('tasks:list')}?view=content")
    else:
        form = FormClass(instance=t, **form_kwargs)

    cancel_url = reverse("tasks:project_detail", args=[t.project.pk]) if t.project else f"{reverse('tasks:list')}?view=content"
    return render(request, "tasks/form.html", {"form": form, "title": "Edit task", "cancel_url": cancel_url})

# --- DETAIL (podgląd zadania, np. do komentarzy) ---
@login_required
def task_detail(request, pk):
    t = get_object_or_404(Task, pk=pk)
    hide = request.GET.get("hide_comments")

    allowed = (
        t.user_id == request.user.id
        or t.assignees.filter(id=request.user.id).exists()
        or (t.project and t.project.members.filter(id=request.user.id).exists())
    )
    if not allowed:
        return redirect("tasks:list")

    if request.method == "POST":
        form = TaskCommentForm(request.POST)
        if form.is_valid():
            TaskComment.objects.create(task=t, author=request.user, content=form.cleaned_data["content"])
            return redirect("tasks:detail", pk=t.pk)
    else:
        form = TaskCommentForm()

    comments = t.comments.select_related("author").order_by("-created_at")
    return render(request, "tasks/detail.html", {"task": t, "title": "Task details", "comment_form": form, "comments": comments, "hide_comments": hide})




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
        return redirect(f"{reverse('tasks:list')}?view=content")

    return render(request, "tasks/confirm_delete.html", {"task": t})


# ===== PROJEKTY =====
@never_cache
def project_list(request):
    projects = Project.objects.filter(members=request.user).annotate(
        task_count=Count('tasks', distinct=True), # This helps with aggregating the tasks, verified on tests
        open_count=Count(
            'tasks',
            filter=Q(tasks__status__in=['todo', 'in_progress']),
            distinct=True
        )
    )
    priority_filter = request.GET.get('priority', '0')
    if priority_filter and priority_filter != '0':
        projects = projects.filter(priority=priority_filter)

    context = {
        'projects': projects,
        'priorities': Project.PRIORITY, 
        'filters': {
        'priority': priority_filter,
        }
    }
    return render(request, 'tasks/project_list.html', context)


@login_required
def project_create(request):
    if request.method == "POST":
        form = ProjectForm(request.POST, request_user=request.user)
        if form.is_valid():
            p = form.save(commit=False)
            p.created_by = request.user
            p.save()
            form.save_m2m()
            return redirect("tasks:project_detail", pk=p.pk)
    else:
        form = ProjectForm(request_user=request.user)
    
    return render(request, "tasks/project_form.html", {
        "form": form,
        "title": "New project"
    })


@login_required
def tasks_export_csv(request):
    project_id = request.GET.get("project_id")

    qs = Task.objects.filter(
        Q(user=request.user) |
        Q(assignees=request.user) |
        Q(project__members=request.user) |
        Q(project__created_by=request.user)
    ).select_related("project").prefetch_related("assignees").distinct()

    if project_id and project_id.isdigit():
        qs = qs.filter(project_id=int(project_id))

    qs = qs.order_by("project_id", "status", "due_at", "-priority")

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="tasks_export.csv"'

    writer = csv.writer(response)
    writer.writerow([
        "id", "title", "description", "due_at", "priority", "status",
        "component", "sprint", "project_id", "project_name", "assignees"
    ])

    for t in qs:
        assignees = ", ".join(t.assignees.values_list("email", flat=True))
        writer.writerow([
            t.id,
            t.title,
            t.description or "",
            t.due_at.isoformat() if t.due_at else "",
            t.priority,
            t.status,
            t.component or "",
            t.sprint if t.sprint is not None else "",
            t.project_id or "",
            t.project.name if t.project else "",
            assignees,
        ])

    return response

@login_required
@require_POST
def task_move(request):
    try:
        data = json.loads(request.body.decode("utf-8"))
        task_id = int(data.get("task_id"))
        new_priority = int(data.get("priority"))
        new_index = int(data.get("index"))
    except Exception:
        return HttpResponseBadRequest("Invalid JSON payload")

    # zabezpieczenie: user może ruszać tylko swoje taski (albo assigned w grupie, jeśli chcesz)
    try:
        task = Task.objects.get(id=task_id, user=request.user)
    except Task.DoesNotExist:
        return JsonResponse({"ok": False, "error": "Task not found"}, status=404)

    # pobierz taski w docelowej kolumnie (priority) w kolejności position
    qs = list(Task.objects.filter(user=request.user, priority=new_priority).order_by("position", "id"))

    # jeśli task był już w tej kolumnie, wyjmij go z listy
    qs = [t for t in qs if t.id != task.id]

    # wstaw w nowe miejsce (index może być poza zakresem, więc clamp)
    if new_index < 0:
        new_index = 0
    if new_index > len(qs):
        new_index = len(qs)

    qs.insert(new_index, task)

    # ustaw nową kolumnę i przepisz pozycje wszystkim w tej kolumnie
    for i, t in enumerate(qs):
        if t.id == task.id:
            t.priority = new_priority
        if t.position != i:
            t.position = i

    Task.objects.bulk_update(qs, ["priority", "position"])

    return JsonResponse({"ok": True})

@login_required
def tasks_export_pdf(request):
    qs = Task.objects.filter(
        Q(user=request.user) | Q(assignees=request.user) | Q(project__members=request.user)
    ).distinct().order_by("status", "due_at", "-priority")

    return render(request, "tasks/export_pdf.html", {"tasks": qs})


# --- PROJECT DETAIL: uwzględnia członków i widok z 76acd8e ---
@never_cache
@login_required
def project_detail(request, pk):
    p = get_object_or_404(Project, pk=pk)
    if not (p.members.filter(id=request.user.id).exists() or p.created_by_id == request.user.id):
        return redirect("tasks:project_list")

    tasks = p.tasks.all().order_by("status", "-priority", "due_at")

    if request.method == "POST":
        members_form = ProjectMembersForm(request.POST, project=p)
        if members_form.is_valid():
            for u in members_form.cleaned_data["members"]:
                p.members.add(u)
            return redirect("tasks:project_detail", pk=p.pk)
    else:
        members_form = ProjectMembersForm(project=p)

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
            if form.cleaned_state_allows_assignees():
                form.save_m2m()                 # zapis assignees
                for u in form.cleaned_data.get("assignees", []):
                    p.members.add(u)
            else:
                t.assignees.set([])
            return redirect("tasks:project_detail", pk=p.pk)
    else:
        form = ProjectTaskForm(project=p)
    cancel_url = reverse("tasks:project_detail", args=[p.pk])
    return render(request, "tasks/form.html", {"form": form, "title": f"New task in: {p.name}", "cancel_url": cancel_url})


@login_required
def project_update(request, pk):
    p = get_object_or_404(Project, pk=pk)
    if p.created_by_id != request.user.id:
        return HttpResponseForbidden("Only the author can edit this project.")

    if request.method == "POST":
        form = ProjectForm(request.POST, instance=p, request_user=request.user)
        if form.is_valid():
            form.save()
            return redirect("tasks:project_detail", pk=p.pk)
    else:
        form = ProjectForm(instance=p, request_user=request.user)
    return render(request, "tasks/project_form.html", {"form": form, "title": f"Edit project: {p.name}"})


@login_required
def project_detail(request, pk):
    p = get_object_or_404(Project, pk=pk)
    # access: members or author
    if not (p.members.filter(id=request.user.id).exists() or p.created_by_id == request.user.id):
        return redirect("tasks:project_list")

    # tasks in this project (with filters like in Tasks page)
    tasks = p.tasks.select_related("user").prefetch_related("assignees").order_by("status", "due_at")
    component = request.GET.get("component", "").strip()
    sprint = request.GET.get("sprint", "").strip()
    severity = request.GET.get("severity", "").strip()
    query = request.GET.get("q", "").strip()
    if component:
        tasks = tasks.filter(component__iexact=component)
    if sprint and sprint.isdigit():
        tasks = tasks.filter(sprint=int(sprint))
    if severity:
        tasks = tasks.filter(severity__iexact=severity)
    if query:
        tasks = tasks.filter(title__icontains=query)
    priority_sections_project = [
        ("Urgent", tasks.filter(priority=4)),
        ("High", tasks.filter(priority=3)),
        ("Medium", tasks.filter(priority=2)),
        ("Low", tasks.filter(priority=1)),
    ]

    # handle POSTs: add members OR add comment
    if request.method == "POST":
        if request.POST.get("_type") == "project_comment":
            cform = ProjectCommentForm(request.POST)
            if cform.is_valid():
                ProjectComment.objects.create(project=p, author=request.user, content=cform.cleaned_data["content"])
                return redirect(f"{reverse('tasks:project_detail', args=[p.pk])}?section=comments")
            members_form = ProjectMembersForm(project=p)
        else:
            members_form = ProjectMembersForm(request.POST, project=p)
            if members_form.is_valid():
                for u in members_form.cleaned_data["members"]:
                    p.members.add(u)
                return redirect("tasks:project_detail", pk=p.pk)
            cform = ProjectCommentForm()
    else:
        members_form = ProjectMembersForm(project=p)
        cform = ProjectCommentForm()

    comments = p.comments.select_related("author").order_by("-created_at")
    # helpers for filters in template
    components = (
        p.tasks.exclude(component="").values_list("component", flat=True).distinct().order_by("component")
    )
    severities = [
        ("", "— all —"),
        ("low", "Low"),
        ("medium", "Medium"),
        ("high", "High"),
        ("critical", "Critical"),
    ]
    section = request.GET.get("section", "")

    return render(
        request,
        "tasks/project_detail.html",
        {
            "project": p,
            "tasks": tasks,
            "priority_sections": priority_sections_project,
            "members_form": members_form,
            "comment_form": cform,
            "comments": comments,
            "section": section,
            "components": components,
            "severities": severities,
            "filters": {"component": component, "sprint": sprint, "severity": severity, "q": query},
        },
    )


@login_required
def project_delete(request, pk):
    p = get_object_or_404(Project, pk=pk)
    if p.created_by_id != request.user.id:
        return HttpResponseForbidden("Tylko autor projektu może go usunąć.")

    if request.method == "POST":
        p.delete()
        return redirect(f"{reverse('tasks:project_list')}?view=content")

    return render(request, "tasks/project_confirm_delete.html", {"project": p})


def _user_tasks_qs(request):
    return (
        Task.objects.filter(Q(user=request.user) | Q(assignees=request.user) | Q(project__members=request.user))
        .prefetch_related("assignees", "project")
        .distinct()
        .order_by("status", "due_at", "-priority")
    )
