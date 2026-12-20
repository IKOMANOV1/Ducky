# Ducky — aplikacja do monitorowania rynku kryptowalut

Projekt inżynierski, Informatyka (I stopień), Uniwersytet Śląski w Katowicach.
Autor: Ihor Komanov.

Ducky zestawia dane cenowe kryptowalut z wiadomościami rynkowymi i pomaga zrozumieć,
**dlaczego cena się porusza**. Aplikacja nie udziela porad inwestycyjnych.

## Funkcje

| Moduł | Co robi |
| --- | --- |
| Tabela rynku | 15 kryptowalut: cena, zmiany 1 h / 24 h / 7 dni, wolumen, RSI(14), mini-wykres, lista obserwowanych |
| Wykres | świece lub linia, wolumen, SMA 20/50, panel RSI, przybliżanie kółkiem, przesuwanie, pełny ekran, interwały 15 min – 1 dzień |
| Wiadomości | kanały RSS (CoinDesk, Cointelegraph, Decrypt, Bitcoin Magazine), powiązanie z kryptowalutami, sentyment, typ zdarzenia |
| Grupowanie wiadomości | nagłówki o tym samym wydarzeniu łączone w jedną pozycję (TF-IDF + podobieństwo cosinusowe) |
| Dlaczego to się rusza? | wykrywanie nietypowych ruchów ceny i wskazanie wiadomości, które mogły je wywołać; strzałki na wykresie |
| Pamięć rynku | średnia reakcja ceny po 1 h i 24 h na wiadomości danego typu, także na tle rynku (event study) |
| Wiarygodność źródeł | trafność: odsetek wiadomości, po których cena poszła w kierunku zgodnym z ich wydźwiękiem |
| Wykrywacz pompowania | gwałtowny wzrost ceny i wolumenu bez wiadomości, które by go wyjaśniały |
| Porównanie | 2–6 kryptowalut na jednym wykresie (%), zmienność, maks. obsunięcie, macierz korelacji |
| Symulator strategii | backtest strategii RSI, przecięcia średnich i „kup i trzymaj” z prowizją |
| Alerty | cena, zmiana 24 h, RSI, negatywne wiadomości; powiadomienia z kontekstem (wiadomości + reakcja historyczna) |
| Moderacja | zgłaszanie wiadomości przez użytkowników, kolejka zgłoszeń dla moderatora |
| Administracja | role użytkowników, blokady, źródła RSS, parametry detektorów, dziennik działań |

## Technologie

| Warstwa | Technologie |
| --- | --- |
| Serwer | Python 3.12, FastAPI, SQLAlchemy 2, Alembic, pandas |
| Analiza tekstu | VADER + słownik domenowy, własna implementacja TF-IDF |
| Baza danych | PostgreSQL 16 |
| Klient | React 18, Vite, TradingView Lightweight Charts |
| Uruchomienie | Docker Compose |

## Uruchomienie

```bash
cp .env.example .env        # ustaw własne hasła
docker compose up -d --build
```

- Aplikacja: http://localhost:5173
- Dokumentacja API (Swagger): http://localhost:8000/docs (port z `BACKEND_PORT` w `.env`)
- Konto superadministratora: dane z pliku `.env`

Jeśli port jest zajęty (`port is already allocated` / `address already in use`), zmień `DB_PORT`,
`BACKEND_PORT` lub `FRONTEND_PORT` w pliku `.env`. Kto zajmuje port: `lsof -nP -iTCP:8000 -sTCP:LISTEN`.

### Aktualizacja

```bash
git pull
docker compose up -d --build
```

Schemat bazy aktualizuje się sam przy starcie (migracje Alembic). Baza utworzona przez starszą wersję
jest rozpoznawana i uzupełniana bez utraty danych.

## Źródła danych

| Dane | Źródło | Odświeżanie |
| --- | --- | --- |
| Świece cenowe (OHLCV) | publiczne API Binance (`/api/v3/klines`) | co 60 s |
| Wiadomości | kanały RSS (lista edytowalna w panelu administratora) | co 10 min |

Przy pierwszym uruchomieniu pobierane jest 1000 świec godzinowych (ok. 6 tygodni) dla każdej kryptowaluty.
Pamięć rynku i ranking źródeł rosną z czasem — wymagają wiadomości, od których minęły 24 godziny.

## Metody

- **RSI** — metoda Wildera (1978), wygładzanie wykładnicze z α = 1/14.
- **Sentyment** — VADER (Hutto, Gilbert 2014) rozszerzony o słownik terminów rynkowych; ≥ 0,15 pozytywny, ≤ −0,15 negatywny.
  Ograniczenie: model ocenia słowa, nie sens zdania (np. „upgrade cuts failures” bywa oceniony negatywnie).
- **Istotny ruch ceny** — zmiana świecy godzinowej większa od progu procentowego i od k·σ zmian godzinowych.
- **Powiązanie z wiadomościami** — ocena = istotność (moneta / cały rynek) × bliskość w czasie × siła sentymentu × zgodność kierunku.
- **Pamięć rynku** — stopa zwrotu po 1 h i 24 h od publikacji; stopa ponadprzeciętna = zwrot monety − zwrot BTC.
- **Grupowanie** — wektory TF-IDF nagłówków, podobieństwo cosinusowe ≥ 0,35 w oknie 48 h.
- **Pompowanie** — wzrost ≥ 5% w 1 h (lub ≥ 8% w 3 h) i wolumen ≥ 3 × mediana z 24 h; brak wiadomości podnosi poziom ostrzeżenia.

Progi można zmieniać w panelu administratora (Parametry detektorów).

## Role użytkowników (RBAC)

| Rola | Poziom | Uprawnienia |
| --- | --- | --- |
| Gość | — | podgląd rynku, wykresów, wiadomości, porównania, symulatora i analiz |
| Użytkownik | 10 | lista obserwowanych, alerty i powiadomienia, zgłaszanie wiadomości |
| Moderator | 20 | + kolejka zgłoszeń, ukrywanie wiadomości, poprawa kryptowalut, czasowe blokady |
| Administrator | 30 | + role użytkowników, źródła RSS, parametry detektorów, dziennik działań |
| Superadministrator | 40 | wszystko; jedyny może nadawać rolę administratora |

Można zarządzać tylko kontem o niższym poziomie i nadawać tylko rolę niższą od własnej.
Działania moderatorów i administratorów trafiają do tabeli `audit_log`.

## Testy

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
ENABLE_SCHEDULER=0 pytest
```

Testy korzystają z SQLite w pamięci i nie wymagają internetu.

## Struktura repozytorium

```
backend/
  app/
    main.py            # punkt wejścia FastAPI, dane początkowe
    models.py          # model danych (SQLAlchemy)
    migrations.py      # uruchamianie migracji Alembic przy starcie
    rbac.py            # role, uprawnienia, reguły hierarchii
    security.py        # hasła (bcrypt), JWT, kontrola uprawnień
    scheduler.py       # zadania w tle: ceny, wiadomości, grupowanie, alerty
    catalog.py         # monitorowane kryptowaluty i ich nazwy w wiadomościach
    settings_store.py  # parametry detektorów
    routers/           # auth, users, coins, news, analytics, alerts, admin
    services/
      prices.py        # świece z API Binance
      market.py        # tabela rynku
      indicators.py    # RSI, SMA
      news.py          # kanały RSS, powiązanie z kryptowalutami
      sentiment.py     # VADER + słownik domenowy
      clustering.py    # TF-IDF, grupowanie wiadomości
      moves.py         # „Dlaczego to się rusza?”
      events.py        # typy zdarzeń, pamięć rynku, ranking źródeł
      pump.py          # wykrywacz pompowania
      compare.py       # porównanie kryptowalut, korelacje
      backtest.py      # symulator strategii
      alerts.py        # sprawdzanie alertów, powiadomienia z kontekstem
  migrations/          # migracje Alembic
  tests/               # testy pytest
frontend/
  src/
    pages/             # Rynek, Kryptowaluta, Porównanie, Symulator, Analizy, Alerty, Panel
    components/        # wykresy, wiadomości, alerty, okna dialogowe
docs/                  # diagramy i materiały do pracy
```
