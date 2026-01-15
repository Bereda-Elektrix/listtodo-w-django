ListToDO — menedżer zadań z projektami i współdzieleniem

Aplikacja Django do zarządzania zadaniami: prywatnymi i projektowymi.
Pozwala tworzyć własne zadania, współdzielić je z innymi (bez zakładania projektu), tworzyć projekty, dodawać członków i przypisywać do nich zadania.

UI zawiera baner (static/img/hero.jpg) i stały box „Projekt Apsi Zespół 4” w prawym dolnym rogu.

Spis treści

Funkcje

Wymagania

Szybki start

Konfiguracja

Architektura i struktura

Modele danych

Routing (URLs)

Uprawnienia i bezpieczeństwo

Formularze i UX

Statyczne pliki i layout

Testy (opcjonalnie)

Typowe problemy

Roadmapa

Zespół

Licencja

Funkcje

✅ Zadania prywatne — tworzenie, edycja, usuwanie.

🤝 Współdzielenie zadań prywatnych — opcjonalne dodanie współwykonawców (assignees) bez tworzenia projektu (zadanie pojawia się w sekcji Shared tasks w zakładce Projects).

🧩 Projekty — tworzenie, edycja, usuwanie, dodawanie członków.

📌 Zadania projektowe — przypisywanie do członków projektu, lista zadań w ramach projektu.

🧭 Widok główny — lista łączna: własne + przypisane + projektowe.

🔐 Autoryzacja — logowanie/wylogowanie/rejestracja (Django auth + widok signup).

🗓️ Termin — data i czas dzięki <input type="datetime-local">.

Wymagania

Python 3.12+

Django 5.x

SQLite (dev, domyślnie)

Przeglądarka obsługująca <input type="datetime-local"> (Chrome, Edge itp.)

Szybki start
# 1) Virtualenv
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# cmd:
# .\.venv\Scripts\activate

# 2) Zależności (jeśli masz requirements.txt)
pip install -r requirements.txt
# lub minimalnie:
# pip install django

# 3) Migracje i konto admina (opcjonalnie)
python manage.py migrate
python manage.py createsuperuser

# 4) Uruchomienie dev
python manage.py runserver


Odwiedź: http://127.0.0.1:8000/

Jeśli włączysz produkcyjny tryb (DEBUG=False), ustaw ALLOWED_HOSTS (np. ["127.0.0.1","localhost"]) i wykonaj collectstatic.

Konfiguracja

Plik: todo/settings.py (kluczowe fragmenty)

LOGIN_REDIRECT_URL = "tasks:list"
LOGOUT_REDIRECT_URL = "accounts:login"
LOGIN_URL = "accounts:login"

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]  # katalog ze statykami (dev)

# Dev:
DEBUG = True
ALLOWED_HOSTS = []

# Prod (przykład):
# DEBUG = False
# ALLOWED_HOSTS = ["twoja-domena.pl", "127.0.0.1", "localhost"]

Architektura i struktura
accounts/                      # rejestracja (signup), auth (Django)
tasks/
  models.py                    # Task, Project
  forms.py                     # PersonalTaskForm, ProjectTaskForm, ProjectForm, ProjectMembersForm
  views.py                     # logika zadań i projektów
  urls.py
templates/
  base.html                    # layout, nawigacja, hero, box zespołu
  tasks/
    list.html
    form.html
    confirm_delete.html
    project_list.html
    project_form.html
    project_detail.html
    project_confirm_delete.html
static/
  img/hero.jpg                 # baner strony
todo/
  settings.py
  urls.py
db.sqlite3                     # baza (dev)

Modele danych

Project

name: CharField

created_by: ForeignKey(User)

members: ManyToMany(User)

created_at: DateTime (auto_now_add=True)

Task

user: ForeignKey(User) — autor

title: CharField, description: TextField

due_at: DateTimeField(null/blank) — termin

priority: IntegerField(choices=[Low/Med/High/Urgent])

done: BooleanField

project: ForeignKey(Project, null/blank) — None dla zadań prywatnych

assignees: ManyToMany(User, blank=True) — współwykonawcy (dla prywatnych jako „share”, dla projektowych – członkowie projektu)

Domyślne sortowanie (Meta): ["done", "-priority", "due_at"].

Routing (URLs)

Główne (z tasks/urls.py):

/ — lista zadań (własne + przypisane + projektowe) — name: tasks:list

/create/ — nowe prywatne zadanie — tasks:create

/<pk>/edit/ — edycja zadania — tasks:update

/<pk>/delete/ — usunięcie zadania — tasks:delete

Projekty:

/projects/ — lista projektów + Shared tasks — tasks:project_list

/projects/new/ — nowy projekt — tasks:project_create

/projects/<pk>/ — szczegóły projektu (zadania + dodawanie członków) — tasks:project_detail

/projects/<pk>/tasks/new/ — nowe zadanie w projekcie — tasks:project_task_create

/projects/<pk>/edit/ — edycja projektu — tasks:project_update

/projects/<pk>/delete/ — usunięcie projektu — tasks:project_delete

Autoryzacja:

/accounts/ — logowanie/wylogowanie/reset hasła (z django.contrib.auth.urls)

/accounts/signup/ — rejestracja (widok accounts.views.signup)

Uprawnienia i bezpieczeństwo

Zadania prywatne

tworzenie/edycja/usunięcie: autor.

współdzielenie: autor może dodać assignees (pole Work on this task with others).

Zadania projektowe

odczyt: członkowie projektu.

edycja: autor zadania / przypisani / członkowie projektu (obecna implementacja).

usunięcie: autor zadania lub właściciel projektu (project.created_by).

Projekt

odczyt: created_by i members.

edycja/usunięcie: created_by.

dodawanie członków: formularz na stronie projektu (można ograniczyć do created_by — zależnie od polityki).

Ochrona po wylogowaniu: włączone cachowanie/no-store na krytycznych widokach (np. @never_cache dla list zasobów), plus standardowe middleware sesji.

Formularze i UX

PersonalTaskForm

due_at używa <input type="datetime-local">.

share_with_others – checkbox, który aktywuje pole assignees.

Jeśli share_with_others = off ⇒ czyszczenie M2M (wraca do prywatnego).

ProjectTaskForm

assignees ograniczone do project.members.

ProjectForm

nazwa + członkowie.

ProjectMembersForm

dodaje osoby niebędące jeszcze w projekcie.

Statyczne pliki i layout

static/img/hero.jpg — grafika na górze strony.

base.html — nawigacja + hero + sekcja Zespół 4 w prawej dolnej części ekranu.

Linki nawigacyjne:

zalogowany: Zadania, Projekty, Wyloguj,

niezalogowany: Logowanie, Rejestracja.


TODO front-end:
1. Przyciski powinny być jednakowego stylu -- wielkość, fonty, kolory.
2. Przemyśleć trukturę -- np. czy filtrować również zadania w poszczególnych projektach.
3. Szerokość boxów powinna być taka sama w Tasks i Projects.
4. Wysokość pól w ustawieniach powinna być taka sama.
5. Przemyśleć napisy, slogany.
6. Wykonać więcej testów.
7. Dodać component i sprint.

URUCHAMIANIE TESTÓW JEDNOSTKOWYCH.:

- python manage.py test -v 2 
(Opcja verbose, dla konkretnego testu.: test -v 2 [tasks/accounts]) - Mechanika projektów jest częścią Tasków, dlatego uruchamiamy testy dla jednego i drugiego.

BUDOWANIE APLIKACJI PRZY POMOCY DOCKERA:
- Aplikacja została zahostowana pod adresem: https://listtodo-app-hybnf0ava7f9fvf5.francecentral-01.azurewebsites.net/?view=content
- Aby wprowadzać zmiany należy przejść do brancha project_demonstration
- Następnie przy pomocy WSL klonujemy repozytorium z powyższego brancha
- W Linux Subsystem odpalamy Dockera:
  - docker build -t nexreon/listtodo-app:v1 .
  - docker push nexreon/listtodo-app:v1
- Po tych dwóch poleceniach prośba o powiadomienie mnie aby odpalić aplikację jeszcze raz

KOMPILOWANIE DO .EXE:
- Wykonać polecenie:

pyinstaller --onefile --noconsole --add-data "db.sqlite3;." --add-data "static;static" --add-data "templates;templates" --add-data "accounts;accounts" --add-data "tasks;tasks" --add-data "todo;todo" launcher.py

- Wymagana biblioteka pyinstaller. Ustawienia instalatora w launcher.py