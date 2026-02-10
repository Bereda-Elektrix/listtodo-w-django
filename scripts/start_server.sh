#!/bin/bash
# Skrypt uruchamiający serwer deweloperski na macOS/Linux
cd "$(dirname "$0")/.."

# Aktywacja wirtualnego środowiska (jeśli istnieje)
if [ -d "python_env" ]; then
    source python_env/bin/activate
elif [ -d ".venv" ]; then
    source .venv/bin/activate
fi

# Sprawdzenie czy Django jest zainstalowane
python3 -c "import django" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "Instalowanie zależności..."
    pip install -r requirements.txt
fi

# Wykonanie migracji
echo "Wykonywanie migracji..."
python3 manage.py migrate

# Uruchomienie serwera
echo "Uruchamianie serwera Django..."
python3 manage.py runserver 0.0.0.0:8000
