# ListToDo: zadania i projekty zespołowe

Aplikacja webowa w **Django** do prowadzenia zadań własnych i zespołowych. Zadanie można współdzielić z wybranymi osobami albo przypisać do projektu z członkami.

## Funkcje

- zadania prywatne, współdzielone i projektowe, z terminem i statusem
- zależności między zadaniami i między projektami
- filtry, kalendarz miesięczny i tygodniowy, wykres postępu
- komentarze i powiadomienia
- eksport do CSV i PDF
- konta użytkowników z logowaniem i zmianą hasła

**Technologie:** Python, Django, SQLite lokalnie i Azure SQL na serwerze, Docker, GitHub Actions, Jenkins

## Uruchomienie

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Aplikacja działa wtedy pod `http://localhost:8000`.

## Testy

```bash
python manage.py test
```

## Konfiguracja

| Zmienna | Znaczenie |
|---|---|
| `SECRET_KEY` | klucz aplikacji; wymagany na Azure |
| `DEBUG` | `1` (domyślnie) lub `0` |
| `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` | skrzynka do wysyłki; bez hasła wiadomości trafiają do konsoli |

## O projekcie

Czteroosobowy projekt studencki, Politechnika Warszawska.

Mój wkład: lista zadań z filtrami i statusami, widoki kalendarza, interfejs eksportu, zależności między projektami oraz poprawka dostępu do zadań prywatnych.
