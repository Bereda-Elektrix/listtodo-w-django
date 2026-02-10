from __future__ import annotations
import calendar
import csv
import io
import json
from datetime import date, datetime
from typing import Any, Dict, List, Optional, Union

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Count, Case, When, Value, BooleanField, QuerySet
from django.http import (
    HttpRequest,
    HttpResponse,
    HttpResponseBadRequest,
    HttpResponseForbidden,
    JsonResponse,
)
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from django.db.models.functions import TruncMonth, TruncDay, TruncDate

from .forms import (
    PersonalTaskForm,
    ProjectCommentForm,
    ProjectForm,
    ProjectMembersForm,
    ProjectTaskForm,
    TaskCommentForm,
)
from .models import Project, ProjectComment, Task, TaskComment

User = get_user_model()


# ===== ZADANIA (lista: własne, przypisane, projektowe) =====
@login_required
def task_list(request: HttpRequest) -> HttpResponse:
    """
    Display the main task list (board) with filtering and sorting options.

    Args:
        request (HttpRequest): The incoming HTTP request.

    Returns:
        HttpResponse: The rendered task list page.
    """
    # baza dostępu (bez dubli)
    base_qs = (
    Task.objects.filter(
        Q(user=request.user) |
        Q(assignees=request.user) |
        Q(project__members=request.user)
    )
    .select_related("project")
    .prefetch_related("assignees")
    .distinct()
    .annotate(
        assignees_other_count=Count(
            "assignees",
            filter=~Q(assignees=request.user),
            distinct=True
        ),
    )
    .annotate(
        is_group=Case(
            When(project__isnull=False, then=Value(True)),               # task projektowy = grupowy
            When(assignees_other_count__gt=0, then=Value(True)),         # solo task ale z kimś przypisanym = grupowy
            default=Value(False),
            output_field=BooleanField(),
        )
    )
)


    # GET params
    q = request.GET.get("q", "").strip()
    component = request.GET.get("component", "").strip()
    sprint = request.GET.get("sprint", "").strip()
    priority_filter = request.GET.get("priority", "0").strip()

    private_flag = request.GET.get("private") == "1"
    group_flag = request.GET.get("group") == "1"
    finished_flag = request.GET.get("finished") == "1"

    status_filter = request.GET.get("status", "all")   # todo / in_progress / all
    show_done = request.GET.get("show_done") == "1"    # 1 = pokaż done w boardzie
    due_filter = request.GET.get("due")                # np. 7 dni

    qs = base_qs

    # wyszukiwanie
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q))

    # component
    if component:
        qs = qs.filter(component__iexact=component)

    # sprint: blokada sprint=0
    if sprint and sprint.isdigit():
        s = int(sprint)
        if s > 0:
            qs = qs.filter(sprint=s)

    # priority
    if priority_filter.isdigit() and priority_filter != "0":
        qs = qs.filter(priority=int(priority_filter))

    # private/group
    if private_flag:
        qs = qs.filter(is_group=False)

    if group_flag:
        qs = qs.filter(is_group=True)

    # status filter (bez done)
    if status_filter == "todo":
        qs = qs.filter(status="todo")
    elif status_filter == "in_progress":
        qs = qs.filter(status="in_progress")
    else:
        qs = qs.filter(status__in=["todo", "in_progress"])

    # due window
    if due_filter and due_filter.isdigit():
        days = int(due_filter)
        today = timezone.localdate()
        qs = qs.filter(
            due_at__date__gte=today,
            due_at__date__lte=today + timezone.timedelta(days=days),
        )

    # done handling:
    # - finished_flag => tylko done
    # - w innym wypadku: done tylko gdy show_done==True
    if finished_flag:
        qs = base_qs.filter(status="done")
    else:
        if not show_done:
            qs = qs.exclude(status="done")

    qs = qs.order_by("status", "due_at", "-priority")

    # dropdown components (z bazy dostępu)
    components = (
        base_qs.exclude(component="")
        .values_list("component", flat=True)
        .distinct()
        .order_by("component")
    )

    # board sections
    priority_map = [(4, "Urgent"), (3, "High"), (2, "Med"), (1, "Low"), (0, "All")]
    priority_sections = []
    for val, label in priority_map:
        group = qs if val == 0 else qs.filter(priority=val)
        priority_sections.append((label, group))

    base_done = (
        base_qs.filter(status="done", sprint__isnull=False)
        .exclude(sprint=0)
        .distinct()
    )

    sprints_breakdown = list(
        base_done.values("sprint").annotate(done_tasks=Count("id", distinct=True)).order_by("-sprint")
    )
    done_total = base_done.values("id").distinct().count()
    sprints_done = len(sprints_breakdown)

    max_done = max([r["done_tasks"] for r in sprints_breakdown], default=1)
    for r in sprints_breakdown:
        r["pct"] = min(100, int(round(r["done_tasks"] * 100 / max_done)))

    done_tasks = base_qs.filter(status="done")
    if not show_done:
        done_tasks = []

    current_year = timezone.now().year
    years = list(range(current_year - 4, current_year + 1))

    selected_year = request.GET.get("year")
    try:
        selected_year = int(selected_year) if selected_year else current_year
    except ValueError:
        selected_year = current_year

    months_list = [(i, timezone.datetime(2000, i, 1).strftime("%B")) for i in range(1, 13)]

    selected_month = request.GET.get("month")
    try:
        selected_month = int(selected_month) if selected_month else ""
    except ValueError:
        selected_month = ""

    return render(request, "tasks/list.html", {
        "priority_sections": priority_sections,
        "priorities": Task.PRIORITY,
        "components": components,
        "done_total": done_total,
        "sprints_done": sprints_done,
        "sprints_breakdown": sprints_breakdown,
        "done_tasks": done_tasks,
        "years": years,
        "selected_year": selected_year,
        "months": months_list,
        "selected_month": selected_month,
        "filters": {
            "q": q,
            "component": component,
            "sprint": sprint,
            "priority": priority_filter,
            "private": private_flag,
            "group": group_flag,
            "finished": finished_flag,
            "status": status_filter,
            "show_done": show_done,
            "due": due_filter,
        },
        "done_tasks": done_tasks,
    })


@login_required
def calendar_view(request: HttpRequest) -> HttpResponse:
    """
    Display a monthly calendar view of tasks and projects.

    Args:
        request (HttpRequest): The incoming HTTP request.

    Returns:
        HttpResponse: The rendered calendar page.
    """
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
        Task.objects.filter(due_at__year=year, due_at__month=month)
        .filter(Q(user=request.user) | Q(assignees=request.user) | Q(project__members=request.user))
        .distinct()
        .select_related("project")
        .prefetch_related("assignees")
    )

    projects_qs = (
        Project.objects.filter(due_at__year=year, due_at__month=month)
        .filter(Q(members=request.user) | Q(created_by=request.user))
        .distinct()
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

    return render(request, "tasks/calendar.html", {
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
        "month_start": current.strftime("%Y-%m-%d"),
    })


@login_required
def calendar_week(request: HttpRequest) -> HttpResponse:
    """
    Display a weekly calendar view of tasks and projects.

    Args:
        request (HttpRequest): The incoming HTTP request.

    Returns:
        HttpResponse: The rendered weekly calendar page.
    """
    today = timezone.localdate()
    start_str = request.GET.get("start")
    try:
        start = datetime.strptime(start_str, "%Y-%m-%d").date() if start_str else today
    except Exception:
        start = today

    start = start - timezone.timedelta(days=start.weekday())
    days = [start + timezone.timedelta(days=i) for i in range(7)]

    tasks_qs = (
        Task.objects.filter(due_at__date__gte=days[0], due_at__date__lte=days[-1])
        .filter(Q(user=request.user) | Q(assignees=request.user) | Q(project__members=request.user))
        .distinct()
        .order_by("-priority", "due_at")
    )

    projects_qs = (
        Project.objects.filter(due_at__date__gte=days[0], due_at__date__lte=days[-1])
        .filter(Q(members=request.user) | Q(created_by=request.user))
        .distinct()
        .order_by("-priority", "due_at")
    )

    by_day = {d: {"tasks": [], "projects": []} for d in days}
    for t in tasks_qs:
        if t.due_at:
            by_day[t.due_at.date()]["tasks"].append(t)

    for p in projects_qs:
        if p.due_at:
            by_day[p.due_at.date()]["projects"].append(p)

    weeks_single = [[{
        "date": d,
        "is_today": d == today,
        "tasks": by_day[d]["tasks"],
        "projects": by_day[d]["projects"],
        "count": len(by_day[d]["tasks"]) + len(by_day[d]["projects"]),
    } for d in days]]

    return render(request, "tasks/calendar_week.html", {
        "weeks": weeks_single,
        "month_label": f"Week of {start.strftime('%d %B %Y')}",
        "month": start.month,
        "year": start.year,
        "today": today,
        "week_start": start.strftime("%Y-%m-%d"),
        "prev_week_start": (start - timezone.timedelta(days=7)).strftime("%Y-%m-%d"),
        "next_week_start": (start + timezone.timedelta(days=7)).strftime("%Y-%m-%d"),
    })


# ===== TASK CREATE / UPDATE / DETAIL / DELETE =====
@login_required
def task_create(request: HttpRequest) -> HttpResponse:
    """
    Create a new personal task.

    Args:
        request (HttpRequest): The incoming HTTP request.

    Returns:
        HttpResponse: The rendered task creation form or a redirect.
    """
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
    return render(request, "tasks/task_form.html", {"form": form, "title": "Add task", "cancel_url": cancel_url})


@login_required
def task_update(request: HttpRequest, pk: int) -> HttpResponse:
    """
    Update an existing task.

    Args:
        request (HttpRequest): The incoming HTTP request.
        pk (int): The primary key of the task to update.

    Returns:
        HttpResponse: The rendered task update form or a redirect.
    """
    t = get_object_or_404(Task, pk=pk)

    allowed = (
        t.user_id == request.user.id
        or t.assignees.filter(id=request.user.id).exists()
        or (t.project and t.project.members.filter(id=request.user.id).exists())
    )
    if not allowed:
        return redirect("tasks:list")

    if t.project:
        FormClass, form_kwargs = ProjectTaskForm, {"project": t.project}
    else:
        FormClass, form_kwargs = PersonalTaskForm, {"request_user": request.user}

    if request.method == "POST":
        form = FormClass(request.POST, instance=t, **form_kwargs)
        if form.is_valid():
            obj = form.save(commit=False)
            if obj is not None:
                obj.user = t.user
                obj.project = t.project
                obj.save()
                form.save_m2m()

            if t.project and hasattr(form, "cleaned_state_allows_assignees") and form.cleaned_state_allows_assignees():
                for u in form.cleaned_data.get("assignees", []):
                    t.project.members.add(u)
            return redirect(f"{reverse('tasks:list')}?view=content")
    else:
        form = FormClass(instance=t, **form_kwargs)

    cancel_url = reverse("tasks:project_detail", args=[t.project.pk]) if t.project else f"{reverse('tasks:list')}?view=content"
    return render(request, "tasks/task_form.html", {"form": form, "title": "Edit task", "cancel_url": cancel_url})


@login_required
def task_detail(request: HttpRequest, pk: int) -> HttpResponse:
    """
    Display task details and handle new comments.

    Args:
        request (HttpRequest): The incoming HTTP request.
        pk (int): The primary key of the task.

    Returns:
        HttpResponse: The rendered task detail page or a redirect.
    """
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
    return render(request, "tasks/detail.html", {
        "task": t,
        "title": "Task details",
        "comment_form": form,
        "comments": comments,
        "hide_comments": hide,
    })


@login_required
def task_delete(request: HttpRequest, pk: int) -> HttpResponse:
    """
    Delete a task.

    Args:
        request (HttpRequest): The incoming HTTP request.
        pk (int): The primary key of the task to delete.

    Returns:
        HttpResponse: The rendered confirmation page or a redirect.
    """
    try:
        t = Task.objects.select_related("project", "user").get(pk=pk)
    except Task.DoesNotExist:
        return redirect(f"{reverse('tasks:list')}?view=content")
    allowed = (t.user_id == request.user.id) or (t.project and t.project.created_by_id == request.user.id)
    if not allowed:
        return HttpResponseForbidden("You don't have access to delete this task.")
    if request.method == "POST":
        t.delete()
        return redirect(f"{reverse('tasks:list')}?view=content")
    return render(request, "tasks/confirm_delete.html", {"task": t})


# ===== PROJEKTY =====
@never_cache
@login_required
def project_list(request: HttpRequest) -> HttpResponse:
    """
    Display the list of projects with filtering options.

    Args:
        request (HttpRequest): The incoming HTTP request.

    Returns:
        HttpResponse: The rendered project list page.
    """
    base_qs = (
        Project.objects
        .filter(Q(members=request.user) | Q(created_by=request.user))
        .distinct()
        .annotate(
            task_count=Count("tasks", distinct=True),
            open_count=Count(
                "tasks",
                filter=Q(tasks__status__in=["todo", "in_progress"]),
                distinct=True
            ),
            member_count=Count("members", distinct=True),
        )
    )

    projects = base_qs

    # GET params
    q = request.GET.get("q", "").strip()
    component = request.GET.get("component", "").strip()
    sprint = request.GET.get("sprint", "").strip()
    priority_filter = request.GET.get("priority", "0").strip()

    status_filter = request.GET.get("status", "all")
    show_done = request.GET.get("show_done") == "1"
    finished_flag = request.GET.get("finished") == "1"
    due_filter = request.GET.get("due")

    private_flag = request.GET.get("private") == "1"
    group_flag = request.GET.get("group") == "1"

    # search
    if q:
        projects = projects.filter(Q(name__icontains=q) | Q(description__icontains=q))

    # component
    if component:
        projects = projects.filter(component__iexact=component)

    # sprint (blokada sprint=0)
    if sprint.isdigit():
        s = int(sprint)
        if s > 0:
            projects = projects.filter(sprint=s)

    # priority
    if priority_filter.isdigit() and priority_filter != "0":
        projects = projects.filter(priority=int(priority_filter))

    # private/group (projekty prywatne = 1 członek)
    if private_flag:
        projects = projects.filter(member_count__lte=1)

    if group_flag:
        projects = projects.filter(member_count__gt=1)

    # status (bez done)
    if status_filter == "todo":
        projects = projects.filter(status="todo")
    elif status_filter == "in_progress":
        projects = projects.filter(status="in_progress")
    else:
        projects = projects.filter(status__in=["todo", "in_progress"])

    # due window
    if due_filter and due_filter.isdigit():
        days = int(due_filter)
        today = timezone.localdate()
        projects = projects.filter(
            due_at__date__gte=today,
            due_at__date__lte=today + timezone.timedelta(days=days),
        )

    # done handling
    if finished_flag:
        projects = base_qs.filter(done=True)
    else:
        if not show_done:
            projects = projects.filter(done=False)

    # dropdown components
    components = (
        base_qs.exclude(component="")
        .values_list("component", flat=True)
        .distinct()
        .order_by("component")
    )
    priority_map = [(4, "Urgent"), (3, "High"), (2, "Med"), (1, "Low"), (0, "All")]
    priority_sections = []
    for val, label in priority_map:
        group = projects if val == 0 else projects.filter(priority=val)
        priority_sections.append((label, group))


    done_projects = list(base_qs.filter(done=True).order_by("name"))
    projects = projects.order_by("done", "name")

    return render(request, "tasks/project_list.html", {
        "projects": projects,
        "priorities": Project.PRIORITY,
        "components": components,
        "done_projects": done_projects,
        "filters": {
            "q": q,
            "component": component,
            "sprint": sprint,
            "priority": priority_filter,
            "status": status_filter,
            "show_done": show_done,
            "finished": finished_flag,
            "private": private_flag,
            "group": group_flag,
            "due": due_filter,
            "priority_sections": priority_sections,

        },
    })


@login_required
@require_POST
def comment_delete(request: HttpRequest, pk: int) -> HttpResponse:
    """
    Delete a task comment.

    Args:
        request (HttpRequest): The incoming HTTP request.
        pk (int): The primary key of the comment to delete.

    Returns:
        HttpResponse: A redirect or a forbidden response.
    """
    comment = get_object_or_404(TaskComment, pk=pk)

    is_author = comment.author == request.user
    is_task_owner = comment.task.user == request.user

    if is_author or is_task_owner:
        comment.delete()
        return redirect("tasks:detail", pk=comment.task.pk)

    return HttpResponseForbidden("You do not have permission to delete this comment.")

@login_required
def project_create(request: HttpRequest) -> HttpResponse:
    """
    Create a new project.

    Args:
        request (HttpRequest): The incoming HTTP request.

    Returns:
        HttpResponse: The rendered project creation form or a redirect.
    """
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

    return render(request, "tasks/project_form.html", {"form": form, "title": "New project"})


@never_cache
@login_required
def project_detail(request: HttpRequest, pk: int) -> HttpResponse:
    """
    Display project details and handle new comments/members.

    Args:
        request (HttpRequest): The incoming HTTP request.
        pk (int): The primary key of the project.

    Returns:
        HttpResponse: The rendered project detail page or a redirect.
    """
    p = get_object_or_404(Project, pk=pk)
    if not (p.members.filter(id=request.user.id).exists() or p.created_by_id == request.user.id):
        return redirect("tasks:project_list")

    tasks = p.tasks.select_related("user").prefetch_related("assignees").order_by("status", "due_at")

    component = request.GET.get("component", "").strip()
    sprint = request.GET.get("sprint", "").strip()
    severity = request.GET.get("severity", "").strip()
    query = request.GET.get("q", "").strip()

    if component:
        tasks = tasks.filter(component__iexact=component)

    if sprint and sprint.isdigit():
        s = int(sprint)
        if s > 0:
            tasks = tasks.filter(sprint=s)

    if severity:
        tasks = tasks.filter(severity__iexact=severity)

    if query:
        tasks = tasks.filter(title__icontains=query)

    priority_sections_project = [
        ("Urgent", tasks.filter(priority=4)),
        ("High", tasks.filter(priority=3)),
        ("Medium", tasks.filter(priority=2)),
        ("Low", tasks.filter(priority=1)),
        ("All", tasks.filter(priority=0)),
    ]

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

    components = p.tasks.exclude(component="").values_list("component", flat=True).distinct().order_by("component")
    severities = [
        ("", "— all —"),
        ("low", "Low"),
        ("medium", "Medium"),
        ("high", "High"),
        ("critical", "Critical"),
    ]
    section = request.GET.get("section", "")

    return render(request, "tasks/project_detail.html", {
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
    })


@login_required
def project_task_create(request: HttpRequest, pk: int) -> HttpResponse:
    """
    Create a new task within a project.

    Args:
        request (HttpRequest): The incoming HTTP request.
        pk (int): The primary key of the project.

    Returns:
        HttpResponse: The rendered task creation form or a redirect.
    """
    p = get_object_or_404(Project, pk=pk)
    if not (p.members.filter(id=request.user.id).exists() or p.created_by_id == request.user.id):
        return redirect("tasks:project_list")

    if request.method == "POST":
        form = ProjectTaskForm(request.POST, project=p)
        if form.is_valid():
            t = form.save(commit=False)
            t.user = request.user
            t.project = p
            t.save()
            if hasattr(form, "cleaned_state_allows_assignees") and form.cleaned_state_allows_assignees():
                form.save_m2m()
                for u in form.cleaned_data.get("assignees", []):
                    p.members.add(u)
            else:
                t.assignees.set([])
            return redirect("tasks:project_detail", pk=p.pk)
    else:
        form = ProjectTaskForm(project=p)

    cancel_url = reverse("tasks:project_detail", args=[p.pk])
    return render(request, "tasks/task_form.html", {
        "form": form,
        "title": f"New task in: {p.name}",
        "cancel_url": cancel_url,
    })


@login_required
def project_update(request: HttpRequest, pk: int) -> HttpResponse:
    """
    Update an existing project.

    Args:
        request (HttpRequest): The incoming HTTP request.
        pk (int): The primary key of the project to update.

    Returns:
        HttpResponse: The rendered project update form or a redirect.
    """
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
def project_delete(request: HttpRequest, pk: int) -> HttpResponse:
    """
    Delete a project.

    Args:
        request (HttpRequest): The incoming HTTP request.
        pk (int): The primary key of the project to delete.

    Returns:
        HttpResponse: The rendered confirmation page or a redirect.
    """
    p = get_object_or_404(Project, pk=pk)
    if p.created_by_id != request.user.id:
        return HttpResponseForbidden("Tylko autor projektu może go usunąć.")

    if request.method == "POST":
        p.delete()
        return redirect(f"{reverse('tasks:project_list')}?view=content")

    return render(request, "tasks/project_confirm_delete.html", {"project": p})


# ===== EXPORT =====
@login_required
def tasks_export_csv(request: HttpRequest) -> HttpResponse:
    """
    Export tasks to a CSV file.

    Args:
        request (HttpRequest): The incoming HTTP request.

    Returns:
        HttpResponse: A response containing the CSV file attachment.
    """
    project_id = request.GET.get("project_id")

    qs = (
        Task.objects.filter(
            Q(user=request.user) |
            Q(assignees=request.user) |
            Q(project__members=request.user) |
            Q(project__created_by=request.user)
        )
        .select_related("project")
        .prefetch_related("assignees")
        .distinct()
        .order_by("project_id", "status", "due_at", "-priority")
    )

    if project_id and project_id.isdigit():
        qs = qs.filter(project_id=int(project_id))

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
def tasks_export_pdf(request: HttpRequest) -> HttpResponse:
    """
    Export tasks to a PDF file (via HTML rendering).

    Args:
        request (HttpRequest): The incoming HTTP request.

    Returns:
        HttpResponse: The rendered PDF export page.
    """
    qs = (
        Task.objects.filter(
            Q(user=request.user) | Q(assignees=request.user) | Q(project__members=request.user)
        )
        .distinct()
        .order_by("status", "due_at", "-priority")
    )
    return render(request, "tasks/export_pdf.html", {"tasks": qs})


@require_POST
@login_required
def task_move(request: HttpRequest) -> JsonResponse:
    """
    Handle drag-and-drop task reordering/prioritization.

    Args:
        request (HttpRequest): The incoming HTTP request.

    Returns:
        JsonResponse: A JSON response indicating success or failure.
    """
    try:
        data = json.loads(request.body.decode("utf-8"))
        task_id = int(data.get("task_id"))
        new_priority = int(data.get("priority"))
        new_index = int(data.get("index"))
    except Exception:
        return HttpResponseBadRequest("Invalid JSON payload")

    try:
        task = Task.objects.get(id=task_id, user=request.user)
    except Task.DoesNotExist:
        return JsonResponse({"ok": False, "error": "Task not found"}, status=404)


    qs = list(Task.objects.filter(user=request.user, priority=new_priority).order_by("position", "id"))
    qs = [t for t in qs if t.id != task.id]

    if new_index < 0:
        new_index = 0
    if new_index > len(qs):
        new_index = len(qs)

    qs.insert(new_index, task)

    for i, t in enumerate(qs):
        if t.id == task.id:
            t.priority = new_priority
        if getattr(t, "position", None) != i:
            t.position = i

    Task.objects.bulk_update(qs, ["priority", "position"])
    return JsonResponse({"ok": True})


def _user_tasks_qs(request: HttpRequest) -> QuerySet[Task]:
    """
    Get the base QuerySet for user's tasks.

    Args:
        request (HttpRequest): The incoming HTTP request.

    Returns:
        QuerySet[Task]: A QuerySet of tasks visible to the user.
    """
    return (
        Task.objects.filter(Q(user=request.user) | Q(assignees=request.user) | Q(project__members=request.user))
        .prefetch_related("assignees", "project")
        .distinct()
        .order_by("status", "due_at", "-priority")
    )



@login_required
def tasks_progress_chart(request: HttpRequest) -> JsonResponse:
    """
    Generate data for the tasks progress chart.

    Args:
        request (HttpRequest): The incoming HTTP request.

    Returns:
        JsonResponse: JSON data for the chart.
    """
    year = request.GET.get("year")
    month_param = request.GET.get("month")

    base_qs = Task.objects.filter(
        Q(user=request.user) |
        Q(assignees=request.user) |
        Q(project__members=request.user)
    ).distinct()

    total_acc = 0
    done_acc = 0

    if year and year.isdigit():
        y = int(year)
        if month_param and month_param.isdigit():
            d = date(y, int(month_param), 1)
            pre_qs = base_qs.filter(due_at__lt=d)
        else:
            d = date(y, 1, 1)
            pre_qs = base_qs.filter(due_at__lt=d)

        total_acc = pre_qs.count()
        done_acc = pre_qs.filter(status='done').count()

    qs = base_qs
    if year and year.isdigit():
        qs = qs.filter(due_at__year=int(year))

        if month_param and month_param.isdigit():
            qs = qs.filter(due_at__month=int(month_param))
            qs = qs.annotate(period=TruncDate('due_at'))
            date_format = '%d-%m-%Y'
        else:
            qs = qs.annotate(period=TruncMonth('due_at'))
            date_format = '%m-%Y'

    stats = qs.values('period').annotate(
        total_in_period=Count('id'),
        done_in_period=Count('id', filter=Q(status='done'))
    ).order_by('period')

    labels, total_cumsum, done_cumsum = [], [], []

    for r in stats:
        if r['period'] is None: continue
        labels.append(r['period'].strftime(date_format))
        total_acc += r['total_in_period']
        done_acc += r['done_in_period']
        total_cumsum.append(total_acc)
        done_cumsum.append(done_acc)

    return JsonResponse({'labels': labels, 'total': total_cumsum, 'done': done_cumsum})
