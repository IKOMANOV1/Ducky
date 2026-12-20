# 🦆 Ducky — aplikacja do monitorowania rynku kryptowalut

Projekt inżynierski, Informatyka (I stopień), Uniwersytet Śląski w Katowicach.
Autor: Ihor Komanov.

Ducky zestawia dane cenowe kryptowalut z wiadomościami rynkowymi i pomaga zrozumieć,
**dlaczego cena się porusza**. Aplikacja nie udziela porad inwestycyjnych.

## Technologie

| Warstwa | Technologie |
| --- | --- |
| Serwer | Python 3.12, FastAPI, SQLAlchemy, pandas |
| Baza danych | PostgreSQL 16 |
| Klient | React 18, Vite, Chart.js |
| Uruchomienie | Docker Compose |

## Uruchomienie (macOS / Linux / Windows z Dockerem)

```bash
cp .env.example .env        # ustaw własne hasła
docker compose up --build
```

- Aplikacja: http://localhost:5173
- Dokumentacja API (Swagger): http://localhost:8000/docs
- Konto superadministratora: dane z pliku `.env`

Jeśli port jest zajęty (`port is already allocated` / `address already in use`), zmień `DB_PORT`, `BACKEND_PORT` lub `FRONTEND_PORT` w pliku `.env`.
Sprawdzenie, kto zajmuje port: `lsof -nP -iTCP:8000 -sTCP:LISTEN`.

## Testy

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest
```

## Role użytkowników (RBAC)

| Rola | Poziom | Uprawnienia |
| --- | --- | --- |
| Gość | — | podgląd cen, wykresów i wiadomości |
| Użytkownik | 10 | lista obserwowanych, alerty, zgłaszanie wiadomości |
| Moderator | 20 | + moderacja wiadomości, czasowe blokowanie użytkowników |
| Administrator | 30 | + zarządzanie kontami i rolami, źródłami danych, dziennik działań |
| Superadministrator | 40 | wszystko; jedyny może nadawać rolę administratora |

Zasada hierarchii: można zarządzać tylko kontem o niższym poziomie i nadawać tylko rolę niższą od własnej.
Każda zmiana roli i blokada trafia do tabeli `audit_log`.

## Struktura repozytorium

```
backend/
  app/
    main.py            # punkt wejścia FastAPI, dane początkowe
    models.py          # model danych (SQLAlchemy)
    rbac.py            # role, uprawnienia, reguły hierarchii
    security.py        # hasła (bcrypt), JWT, kontrola uprawnień
    routers/           # endpointy: auth, users, coins
    services/
      indicators.py    # RSI (metoda Wildera), SMA
      prices.py        # pobieranie świec z API Binance
  tests/               # testy pytest
frontend/
  src/
    pages/             # Dashboard, logowanie
    components/        # wykresy ceny i RSI
docs/                  # diagramy i materiały do pracy
```

## Plan rozwoju

- [x] Etap 1: architektura, baza danych, logowanie, role, ceny, RSI, wykresy
- [ ] Etap 2: wiadomości i analiza sentymentu, migracje Alembic, cykliczne pobieranie danych
- [ ] Etap 3: „Dlaczego to się rusza?”, grupowanie wiadomości
- [ ] Etap 4: „Pamięć rynku”, ranking wiarygodności źródeł
- [ ] Etap 5: alerty, wykrywacz pompowania, symulator strategii
- [ ] Etap 6: panel moderatora i administratora
