# SPOSÓB GIĘCIA — wersja Docker (Ubuntu)

Dockerowa wersja aplikacji Flask „SPOSÓB GIĘCIA". To ta sama aplikacja co
folder `aplikacja/` w repozytorium — tu opakowana do uruchomienia na serwerze
Ubuntu jednym poleceniem. **Kod jest kopiowany 1:1** (patrz „Workflow zmian").

## Jak to działa

- Aplikacja webowa (Flask + gunicorn) słucha w kontenerze na porcie **5210**.
- Wgrywasz wykaz materiałowy (`.xlsx`/`.xlsm`) → pipeline wykrywa sposób gięcia
  **oraz podpowiada komentarze dla technologów / INFO / KOOP-USŁUGA**
  → pobierasz KOPIĘ wykazu z propozycjami. Oryginał nietknięty.
- Moduł **WGRAJ DO BAZY** dopisuje pozycje do bazy sposobu gięcia,
  a **WGRAJ DO BAZY PODPOWIEDZI** — do bazy komentarzy/INFO/KOOP.

### Gdzie leżą dane

- **Obie bazy — na QNAP** (udział `baza`, CIFS):
  `\\Qnap-energo\baza\.data\sql_data\data\baza_giecia`.
  Tam leżą pliki `baza_sposobu_giecia_v2.xlsx`, `_v3.xlsx`, bazy wgrywane
  (`_wgranie_<data>.xlsx`) oraz **`baza_komentarzy*.xlsx`** (druga baza —
  podpowiedzi komentarzy). Jeden katalog, dwa prefiksy nazw; aplikacja czyta
  je niezależnie. Montowane read-write.
- **Reszta lokalnie** w `./data`: `elementy1.xlsx` (baza elementów), `uploads/`,
  `wyniki/`.

Układ w kontenerze odtwarza strukturę repo, żeby kod działał bez zmian:
```
/app/aplikacja/        # kod aplikacji (app.py, config.py, core/, templates/, static/)
/app/tworzenie_bazy/   # buduj_baze.py — zależność modułu WGRAJ DO BAZY
/mnt/baza_giecia       # baza sposobu gięcia z QNAP (CIFS) — KATALOG_BAZY
/app/aplikacja/{dane,uploads,wyniki}       # z ./data (bind mount)
/app/aplikacja/baza/baza_sposobu_giecia.xlsx  # schemat kolumn (w obrazie; dla WGRAJ DO BAZY)
```

## Wymagania

- Ubuntu x86_64 z Dockerem + `docker compose` v2 oraz `cifs-utils`
  (installer doinstaluje Docker i `cifs-utils`, jeśli brak).
- Wolny port **5210** na hoście (zmienny w `.env`).
- **Dostęp sieciowy do QNAP** (192.168.13.6, SMB port 445) z konta z prawem
  **zapisu** do folderu `baza_giecia` — dane logowania w `.env`.
- ~300 MB na obraz + dane.

> `cifs-utils` jest po stronie **hosta** (serwera Ubuntu) — Docker montuje CIFS
> jądrem hosta. Bez tego pakietu wolumen QNAP się nie zamontuje.

## Instalacja krok po kroku

1. Skopiuj folder na serwer, np.:
   ```bash
   scp -r aplikacja-giecie-docker administrator@192.168.13.185:/home/administrator/Dokumenty/
   ```
2. Wejdź do folderu i uruchom installer **przez `bash`** (kopiowanie z Windows
   przez `scp` gubi bit wykonywalności `+x`, więc `sudo ./install_ubuntu.sh`
   dałoby „nie znaleziono polecenia"):
   ```bash
   cd /home/administrator/Dokumenty/aplikacja-giecie-docker
   sudo bash install_ubuntu.sh
   ```
   Installer: sprawdzi root → doinstaluje Docker (gdy brak) → utworzy `.env`
   z `.env.example`. **Za pierwszym razem zatrzyma się** i poprosi o uzupełnienie
   danych QNAP w `.env`.
3. Wpisz w `.env` login i hasło QNAP (pola `TU_WPISZ_*`) i uruchom installer
   ponownie — zbuduje i wystartuje kontener, wypisze adres.
4. Otwórz `http://192.168.13.185:5210`.

### Druga instancja obok produkcyjnej (wersja testowa na 5211)

Żeby sprawdzić nową wersję, nie ruszając działającej na 5210, postaw ją jako
osobny projekt Dockera — obie korzystają z tej samej bazy na QNAP:

```bash
cp -r aplikacja-giecie-docker aplikacja-giecie-docker-5211
cd aplikacja-giecie-docker-5211
# w .env ustaw OBA pola (sam PORT nie wystarczy — bez zmiany nazwy projektu
# Docker podmieniłby kontener produkcyjny):
#   PORT=5211
#   NAZWA_PROJEKTU=aplikacja-giecie-5211
docker compose up -d --build
```
Sprawdzasz na `http://192.168.13.185:5211`. Gdy wersja jest dobra, przenosisz
kod do katalogu produkcyjnego i tam robisz `docker compose up -d --build`,
a instancję testową kasujesz (`docker compose down` w folderze `-5211`).

### Wariant ręczny (bez installera)
```bash
cp .env.example .env
# uzupełnij QNAP_USERNAME i QNAP_PASSWORD w .env (pola TU_WPISZ_*)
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

Baza sposobu gięcia leży na **QNAP** (`baza_giecia`) — pliki v2/v3 i wgrywane
widać wprost na udziale. Elementy, uploady i wyniki są lokalnie w `./data/` —
`data/dane/elementy1.xlsx` można podmienić bez przebudowy.

## Workflow zmian (WAŻNE)

Zmiany w aplikacji robimy **w folderze `aplikacja/` w repozytorium**, testujemy
tam, a potem przenosimy kod tutaj:

```
repo/aplikacja/*            ->  aplikacja-giecie-docker/aplikacja/
repo/tworzenie_bazy/buduj_baze.py  ->  aplikacja-giecie-docker/tworzenie_bazy/
```
(kopiuj sam KOD — folderu `data/` nie nadpisuj, a schematu
`aplikacja/baza/baza_sposobu_giecia.xlsx` **nie usuwaj** — jest wymagany przez
WGRAJ DO BAZY). Następnie na serwerze: `docker compose up -d --build`.

Docelowe przeniesienie na serwer Ubuntu robimy skillem
`/przenies-python-na-ubuntu`.

## Troubleshooting

- **Port 5210 zajęty** — zmień `PORT` w `.env` i `docker compose up -d`.
- **Aplikacja nie wstaje / ImportError buduj_baze** — sprawdź, czy folder
  `tworzenie_bazy/buduj_baze.py` pojechał do obrazu (jest wymagany przez
  WGRAJ DO BAZY). `docker compose logs giecie` pokaże przyczynę.
- **CIFS: nie montuje udziału QNAP** — najczęściej:
  - użyj **IP** (`QNAP_IP=192.168.13.6`), nigdy nazwy NetBIOS;
  - zły `SMB_VERS` — spróbuj `2.1` lub `2.0` w `.env`;
  - konto bez prawa zapisu do `baza_giecia` (WGRAJ DO BAZY wymaga rw);
  - **po zmianie hasła w `.env` trzeba odtworzyć wolumen:**
    `docker compose down -v && docker compose up -d`;
  - diagnoza: `docker compose logs giecie` i `dmesg | tail` (błędy CIFS jądra).
  - Gdyby montowanie podfolderu `.data/.../baza_giecia` zawodziło, zamontuj
    korzeń udziału (`device: "//${QNAP_IP}/baza"`) i ustaw
    `KATALOG_BAZY=/mnt/baza_giecia/.data/sql_data/data/baza_giecia`.
- **Brak plików bazy na stronie** — w folderze QNAP `baza_giecia` muszą być pliki
  `baza_sposobu_giecia*.xlsx` (v2/v3). Schemat kolumn dla WGRAJ DO BAZY jest w
  obrazie (`aplikacja/baza/baza_sposobu_giecia.xlsx`) — nie usuwaj go.
- **Duży wykaz — timeout** — gunicorn ma `--timeout 180`; dla bardzo dużych
  plików zwiększ w `Dockerfile` i przebuduj.
- **Polskie znaki w nazwach** — obsługiwane; nazwy plików wynikowych zachowują
  polskie znaki i spacje.

## Różnice Windows ↔ Docker

| | Windows (folder `aplikacja/`) | Docker (Ubuntu) |
|---|---|---|
| Serwer | `python app.py` (dev server Flask) | `gunicorn` (produkcyjny) |
| Debug | `DEBUG=True` domyślnie | `DEBUG=false` (env) |
| Baza sposobu gięcia | lokalnie `aplikacja/baza/` | **QNAP** `baza_giecia` (CIFS, rw) |
| Elementy/uploady/wyniki | `aplikacja/{dane,uploads,wyniki}` | z `./data` (bind mount) |
| Uruchomienie | ręczne | `docker compose` + `restart: unless-stopped` (autostart) |
| Wersje paczek | luźne (`>=`) | przypięte w `requirements.txt` (powtarzalny build) |

Logika, nazwy, format danych — **identyczne** jak w wersji Windows.
