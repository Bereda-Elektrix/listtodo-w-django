# tasks/views.py
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.cache import never_cache
from django.db.models import Q, Case, When, IntegerField, F, Max, Count, Sum
from django.http import HttpResponseForbidden
from django.utils import timezone
from datetime import timedelta

from .models import Task, Project, TaskComment, ProjectComment
from .forms import PersonalTaskForm, ProjectTaskForm, ProjectForm, ProjectMembersForm, TaskCommentForm, ProjectCommentForm

from django.utils import timezone
import calendar
from datetime import date
from datetime import datetime
from django.core.mail import send_mail

@login_required
def email_notification():
        send_mail(
            "Task Created",
            "Here is the message.",
            "listtodo.pw@gmail.com", # SMTP aplikacji 
            ["jan.konarski2.stud@pw.edu.pl"], # Odbiorcy
            fail_silently=False,
        )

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
<<<<<<< HEAD
=======
        .order_by("status", "-priority", "due_at")
>>>>>>> 76acd8e (Poprawiono filtr statusu zadań ('To do', 'In progress', 'Done') i dodany filtr najbliższych zadań (7, 14 dni))
    )

    # Domyślne sortowanie: termin rosnąco, pozycje bez daty na końcu
    qs = qs.annotate(
        has_due=Case(When(due_at__isnull=True, then=1), default=0, output_field=IntegerField())
    ).order_by("has_due", "due_at")

    # Filtry GET: component, sprint, severity
    component = request.GET.get("component", "").strip()
    sprint = request.GET.get("sprint", "").strip()
    severity = request.GET.get("severity", "").strip()  # legacy, no longer used in UI
    query = request.GET.get("q", "").strip()
    priority = request.GET.get("priority", "").strip()
    finished_flag = request.GET.get("finished", "").strip()
    group_flag = request.GET.get("group", "").strip()
    private_flag = request.GET.get("private", "").strip()

    if component:
        qs = qs.filter(component__iexact=component)
    if sprint and sprint.isdigit():
        qs = qs.filter(sprint=int(sprint))
    if severity:
        qs = qs.filter(severity__iexact=severity)
    if query:
        qs = qs.filter(title__icontains=query)
    if priority and priority.isdigit():
        val = int(priority)
        if val in (1, 2, 3, 4):
            qs = qs.filter(priority=val)
    if finished_flag == "1":
        qs = qs.filter(done=True)
    if group_flag == "1":
        qs = qs.filter(Q(project__isnull=False) | Q(assignees__isnull=False))
    if private_flag == "1":
        qs = qs.filter(project__isnull=True).filter(assignees__isnull=True)

    # Lista komponentów do wyboru (distinct z obecnych zadań użytkownika)
    components = (
        Task.objects.filter(
            Q(user=request.user) |
            Q(assignees=request.user) |
            Q(project__members=request.user)
        )
        .exclude(component="")
        .values_list("component", flat=True)
        .distinct()
        .order_by("component")
    )

    priorities_choices = [
        ("", "— all —"),
        ("1", "Low"),
        ("2", "Medium"),
        ("3", "High"),
        ("4", "Urgent"),
    ]

    return render(
        request,
        "tasks/list.html",
        {
            "tasks": qs,
            # Sekcje w ustalonej kolejności: Urgent, High, Medium, Low
            "priority_sections": [
                ("Urgent", qs.filter(priority=4)),
                ("High", qs.filter(priority=3)),
                ("Medium", qs.filter(priority=2)),
                ("Low", qs.filter(priority=1)),
            ],
            "filters": {"component": component, "sprint": sprint, "priority": priority, "q": query, "finished": finished_flag, "group": group_flag, "private": private_flag},
            "components": components,
            "priorities": priorities_choices,
        },
    )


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
            t = form.save(commit=False)
            t.user = request.user
            t.project = None           # to jest zadanie prywatne
            t.save()
            form.save_m2m()            # zapis M2M (assignees gdy share_with_others=on)
            # Po dodaniu pokaż listę zadań (widok treści)
            from django.urls import reverse
            return redirect(f"{reverse('tasks:list')}?view=content")
    else:
        form = PersonalTaskForm(request_user=request.user)

    from django.urls import reverse
    cancel_url = f"{reverse('tasks:list')}?view=content"
    return render(request, "tasks/form.html", {"form": form, "title": "Add task", "cancel_url": cancel_url})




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
            from django.urls import reverse
            return redirect(f"{reverse('tasks:list')}?view=content")
    else:
        form = FormClass(instance=t, **form_kwargs)

    from django.urls import reverse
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
        from django.urls import reverse
        return redirect(f"{reverse('tasks:list')}?view=content")

    return render(request, "tasks/confirm_delete.html", {"task": t})


# ===== PROJEKTY =====
@never_cache
@login_required
def project_list(request):
    q = request.GET.get("q", "").strip()
    finished_flag = request.GET.get("finished", "").strip()
    group_flag = request.GET.get("group", "").strip()
    private_flag = request.GET.get("private", "").strip()

    projects_qs = (
        Project.objects.filter(members=request.user)
        | Project.objects.filter(created_by=request.user)
    ).annotate(
        last_task_update=Max("tasks__updated_at"),
        member_count=Count("members", distinct=True),
        task_count=Count("tasks", distinct=True),
        open_count=Sum(Case(When(tasks__done=False, then=1), default=0, output_field=IntegerField())),
    ).distinct()

<<<<<<< HEAD
    if q:
        projects_qs = projects_qs.filter(name__icontains=q)
    if finished_flag == "1":
        projects_qs = projects_qs.filter(open_count=0, task_count__gt=0)
    if group_flag == "1":
        projects_qs = projects_qs.filter(member_count__gt=1)
    if private_flag == "1":
        projects_qs = projects_qs.filter(member_count__lte=1)

    # Order by priority: Urgent (4) -> High (3) -> Medium (2) -> Low (1)
    # Optional filtering by project priority via 'severity' GET (low/medium/high/urgent)
    severity = request.GET.get("severity", "").strip()
    priority_map = {"low": 1, "medium": 2, "high": 3, "urgent": 4}
    if severity in priority_map:
        projects_qs = projects_qs.filter(priority=priority_map[severity])

    projects = projects_qs.order_by("-priority", "-created_at")
    # components/severities for filter selects
    components = (
        Task.objects.filter(
            Q(user=request.user) | Q(assignees=request.user) | Q(project__members=request.user)
        )
        .exclude(component="")
        .values_list("component", flat=True)
        .distinct()
        .order_by("component")
=======
    shared_tasks = (
        Task.objects.filter(Q(assignees=request.user) | Q(project__members=request.user))
        .select_related("project", "user")
        .prefetch_related("assignees")
        .order_by("status", "-priority", "due_at")
>>>>>>> 76acd8e (Poprawiono filtr statusu zadań ('To do', 'In progress', 'Done') i dodany filtr najbliższych zadań (7, 14 dni))
    )
    severities = [
        ("", "— all —"),
        ("low", "Low"),
        ("medium", "Medium"),
        ("high", "High"),
        ("urgent", "Urgent"),
    ]

    # Shared tasks no longer displayed here

    return render(
        request,
        "tasks/project_list.html",
        {
            "projects": projects,
            "filters": {
                "q": q,
                "finished": finished_flag,
                "group": group_flag,
                "private": private_flag,
                "component": request.GET.get("component", ""),
                "sprint": request.GET.get("sprint", ""),
                "severity": request.GET.get("severity", ""),
            },
            "components": components,
            "severities": severities,
        },
    )


@login_required
def project_create(request):
    if request.method == "POST":
        form = ProjectForm(request.POST)
        # 1. Initialize task_form immediately for POST
        task_form = ProjectTaskForm(request.POST) 
        
        if form.is_valid():
            p = form.save(commit=False)
            p.created_by = request.user
            p.save()
            p.members.add(request.user)

            initial_title = request.POST.get("title", "").strip()
            if initial_title:
                # 2. Re-initialize with the specific project instance
                task_form = ProjectTaskForm(request.POST, project=p)
                if task_form.is_valid():
                    t = task_form.save(commit=False)
                    t.user = request.user
                    t.project = p
                    t.save()
                    task_form.save_m2m()
            return redirect("tasks:project_detail", pk=p.pk)
    else:
        form = ProjectForm()
        task_form = ProjectTaskForm()
    
    return render(request, "tasks/project_form.html", {
        "form": form, 
        "task_form": task_form, 
        "title": "New project"
    })


<<<<<<< HEAD
# --- PROJECT DETAIL: handled below with comments and members ---
=======
# --- PROJECT DETAIL (inicjalizacja formularza członków – bez request_user) ---
@never_cache
@login_required
def project_detail(request, pk):
    p = get_object_or_404(Project, pk=pk)
    if not (p.members.filter(id=request.user.id).exists() or p.created_by_id == request.user.id):
        return redirect("tasks:project_list")

    tasks = p.tasks.all().order_by("status", "-priority", "due_at")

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
>>>>>>> 76acd8e (Poprawiono filtr statusu zadań ('To do', 'In progress', 'Done') i dodany filtr najbliższych zadań (7, 14 dni))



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

    from django.urls import reverse
    cancel_url = reverse("tasks:project_detail", args=[p.pk])
    return render(request, "tasks/form.html", {"form": form, "title": f"New task in: {p.name}", "cancel_url": cancel_url})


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
def project_detail(request, pk):
    p = get_object_or_404(Project, pk=pk)
    # access: members or author
    if not (p.members.filter(id=request.user.id).exists() or p.created_by_id == request.user.id):
        return redirect("tasks:project_list")

    # tasks in this project (with filters like in Tasks page)
    tasks = p.tasks.select_related("user").prefetch_related("assignees").order_by("done", "due_at")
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
                from django.urls import reverse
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
        from django.urls import reverse
        return redirect(f"{reverse('tasks:project_list')}?view=content")

    return render(request, "tasks/project_confirm_delete.html", {"project": p})


@login_required
def task_list(request):
    qs = Task.objects.filter(
        Q(user=request.user) |
        Q(assignees=request.user) |
        Q(project__members=request.user)
    ).distinct()

    status_filter = request.GET.get("status")

    if status_filter in ["done", "todo", "in_progress"]:
        qs = qs.filter(status=status_filter)

    qs = qs.order_by("status", "due_at", "-priority")

    return render(request, "tasks/list.html", {
        "tasks": qs,
        "status_filter": status_filter,
    })


@login_required
def task_list(request):
    qs = Task.objects.filter(
        Q(user=request.user) |
        Q(assignees=request.user) |
        Q(project__members=request.user)
    ).distinct()

    status_filter = request.GET.get("status")  # todo, in_progress, done, all

    if status_filter in ["done", "todo", "in_progress"]:
        qs = qs.filter(status=status_filter)


    days_param = request.GET.get("days")
    days = None
    if days_param and days_param.isdigit():
        days = int(days_param)
        today = timezone.now().date()
        end_date = today + timedelta(days=days)
        qs = qs.filter(due_at__date__range=(today, end_date))

    qs = qs.order_by("status", "due_at", "-priority")

    return render(request, "tasks/list.html", {
        "tasks": qs,
        "status_filter": status_filter,
        "days": days_param or "all",
    })


