# tasks/urls.py
from django.urls import path
from . import views

app_name = "tasks"

urlpatterns = [
    # Zadania (osobiste i współdzielone w jednym widoku listy)
    path("", views.task_list, name="list"),
    path("calendar/", views.calendar_view, name="calendar"),
    path("calendar/week/", views.calendar_week, name="calendar_week"),
    path("create/", views.task_create, name="create"),
    path("<int:pk>/", views.task_detail, name="detail"),
    path("<int:pk>/edit/", views.task_update, name="update"),
    path("<int:pk>/delete/", views.task_delete, name="delete"),
    path("tasks/export-csv/", views.tasks_export_csv, name="export_csv"),
    path("export/pdf/", views.tasks_export_pdf, name="export_pdf"),
    path("projects/export/csv/", views.projects_export_csv, name="projects_export_csv"),
    path("projects/export/pdf/", views.projects_export_pdf, name="projects_export_pdf"),
    path('tasks_progress_chart/', views.tasks_progress_chart, name='tasks_progress_chart'),
    
    # Projekty
    path("projects/", views.project_list, name="project_list"),
    path("projects/new/", views.project_create, name="project_create"),
    path("projects/<int:pk>/", views.project_detail, name="project_detail"),
    path("projects/<int:pk>/edit/", views.project_update, name="project_update"),   # <-- DODANE
    path("projects/<int:pk>/delete/", views.project_delete, name="project_delete"), # <-- DODANE
    path("projects/<int:pk>/tasks/new/", views.project_task_create, name="project_task_create"),
    path('comment/<int:pk>/delete/', views.comment_delete, name='comment_delete'),
]
