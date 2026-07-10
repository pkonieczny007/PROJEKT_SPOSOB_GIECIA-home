# SPOSÓB GIĘCIA — wersja Docker (Ubuntu)

Dockerowa wersja aplikacji Flask „SPOSÓB GIĘCIA". To ta sama aplikacja co
folder `aplikacja/` w repozytorium — tu opakowana do uruchomienia na serwerze
Ubuntu jednym poleceniem. **Kod jest kopiowany 1:1** (patrz „Workflow zmian").

## Jak to działa

- Aplikacja webowa (Flask + gunicorn) słucha w kontenerze na porcie **5210**.
- Wgrywasz wykaz materiałowy (`.xlsx`/`.xlsm`) → pipeline wykrywa sposób gięcia
  → pobierasz KOPIĘ wykazu z propozycjami. Oryginał nietknięty.
- Moduł **WGRAJ DO BAZY** dopisuje pozycje do bazy sposobu gięcia.
- **Bez zależności zewnętrznych** — brak SQL, brak udziałów sieciowych. Wszystkie
  dane leżą lokalnie w `./data`.

Układ w kontenerze odtwarza strukturę repo, żeby kod działał bez zmian:
```
/app/aplikacja/        # kod aplikacji (app.py, config.py, core/, templates/, static/)
/app/tworzenie_bazy/   # buduj_baze.py — zależność modułu WGRAJ DO BAZY
/app/aplikacja/{baza,dane,uploads,wyniki}  # montowane z ./data (bind mount)
```

## Wymagania

- Ubuntu x86_64 z Dockerem (installer doinstaluje, jeśli brak) + `docker compose` v2.
- Wolny port **5210** na hoście (zmienny w `.env`).
- ~300 MB na obraz + dane.

## Instalacja krok po kroku

1. Skopiuj folder na serwer, np.:
   ```bash
   scp -r aplikacja-giecie-docker administrator@<IP-serwera>:/home/administrator/Dokumenty/
   ```
2. Wejdź do folderu i uruchom installer:
   ```bash
   cd /home/administrator/Dokumenty/aplikacja-giecie-docker
   sudo ./install_ubuntu.sh
   ```
   Installer: sprawdzi root → doinstaluje Docker (gdy brak) → utworzy `.env`
   z `.env.example` → zbuduje i wystartuje kontener → wypisze adres.
3. Otwórz `http://<IP-serwera>:5210`.

### Wariant ręczny (bez installera)
```bash
cp .env.example .env
docker compose up -d --build
```

> Uwaga: pliki z kropką (`.env.example`, `.dockerignore`) bywają ukrywane przez
> QNAP/Samba przy kopiowaniu — jeśli „nie istnieją", sprawdź `ls -la`.

## Codzienna obsługa

| Czynność | Polecenie (z katalogu projektu) |
|---|---|
| Podgląd logów | `docker compose logs -f giecie` |
| Restart | `docker compose restart giecie` |
| Zatrzymanie | `docker compose down` |
| Start po zmianie `.env` | `docker compose up -d` |
| Przebudowa po zmianie kodu | `docker compose up -d --build` |
| Status / healthcheck | `docker compose ps` |

Dane (baza, wgrane wykazy, wyniki) leżą na hoście w `./data/` — można je
podejrzeć, zarchiwizować lub podmienić `data/dane/elementy1.xlsx` bez przebudowy.

## Workflow zmian (WAŻNE)

Zmiany w aplikacji robimy **w folderze `aplikacja/` w repozytorium**, testujemy
tam, a potem przenosimy kod tutaj:

```
repo/aplikacja/*            ->  aplikacja-giecie-docker/aplikacja/
repo/tworzenie_bazy/buduj_baze.py  ->  aplikacja-giecie-docker/tworzenie_bazy/
```
(kopiuj sam KOD — folderu `data/` nie nadpisuj). Następnie na serwerze:
`docker compose up -d --build`.

Docelowe przeniesienie na serwer Ubuntu robimy skillem
`/przenies-python-na-ubuntu`.

## Troubleshooting

- **Port 5210 zajęty** — zmień `PORT` w `.env` i `docker compose up -d`.
- **Aplikacja nie wstaje / ImportError buduj_baze** — sprawdź, czy folder
  `tworzenie_bazy/buduj_baze.py` pojechał do obrazu (jest wymagany przez
  WGRAJ DO BAZY). `docker compose logs giecie` pokaże przyczynę.
- **Brak plików bazy na stronie** — w `./data/baza/` muszą być pliki
  `baza_sposobu_giecia*.xlsx` (w tym `baza_sposobu_giecia.xlsx` jako schemat
  kolumn dla WGRAJ DO BAZY). Po dołożeniu plików odśwież stronę.
- **Duży wykaz — timeout** — gunicorn ma `--timeout 180`; dla bardzo dużych
  plików zwiększ w `Dockerfile` i przebuduj.
- **Polskie znaki w nazwach** — obsługiwane; nazwy plików wynikowych zachowują
  polskie znaki i spacje.

## Różnice Windows ↔ Docker

| | Windows (folder `aplikacja/`) | Docker (Ubuntu) |
|---|---|---|
| Serwer | `python app.py` (dev server Flask) | `gunicorn` (produkcyjny) |
| Debug | `DEBUG=True` domyślnie | `DEBUG=false` (env) |
| Ścieżki danych | `aplikacja/{baza,dane,uploads,wyniki}` | te same, montowane z `./data` |
| Uruchomienie | ręczne | `docker compose` + `restart: unless-stopped` (autostart) |
| Wersje paczek | luźne (`>=`) | przypięte w `requirements.txt` (powtarzalny build) |

Logika, nazwy, format danych — **identyczne** jak w wersji Windows.
