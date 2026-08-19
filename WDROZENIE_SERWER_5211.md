# Wdrożenie na serwer — wersja z podpowiedziami komentarzy (port 5211)

**Adresat: Claude Code działający na serwerze Ubuntu 192.168.13.185.**
Instrukcja napisana przez Claude'a, który przygotował tę zmianę na Windows.

## O co chodzi

Aplikacja „SPOSÓB GIĘCIA" (produkcyjnie na `http://192.168.13.185:5210`) ma dostać
**nową funkcjonalność**: obok podpowiedzi sposobu gięcia podpowiada kolumny
**Komentarz dla technologów / INFO / KOOP-USŁUGA** (prośba technolożki: „żeby
uzupełniały się automatycznie tak jak gięcie").

To **aktualizacja istniejącej aplikacji**, nie nowa migracja. Skill
`/przenies-python-na-ubuntu` służył do *utworzenia* paczki Docker i został już
wykorzystany. **Nie uruchamiaj go ponownie** — nadpisałby działającą konfigurację.

---

## ⚠️ CZYTAJ NAJPIERW: produkcja wyprzedza repozytorium

Wersja działająca na 5210 ma funkcję, **której NIE MA w repozytorium**:

> **„Scal bazę (MERGE + archiwum)"** — trasa `POST /scal-baze`. Scala wszystkie
> pliki bazy z wierzchu katalogu (główną bazę, poczekalnię, stare wgrania)
> w jeden `baza_sposobu_giecia.xlsx`; przy tym samym kluczu wygrywa wpis
> z nowszego pliku, a poprzednie pliki lądują w `backupy/` z datą w nazwie.

Sprawdzone: w repo (`aplikacja/`, `aplikacja-giecie-docker/`, historia gita)
**nie ma ani jednej linijki tego kodu**. Ktoś dodał go bezpośrednio na serwerze.

**Konsekwencja: NIE WOLNO nadpisać kodu na serwerze kodem z QNAP** — skasowałoby
to „Scal bazę". Kolejność jest odwrotna, niż zwykle: **kod z serwera jest
podstawą, a zmiany z QNAP dokładamy do niego.** Szczegóły w kroku 1 i 2.

Użytkownik wprost prosi: **funkcja „Scal bazę" ma zostać zachowana.**

---

## Rozdzielone katalogi baz — „Scal bazę" jest bezpieczne

Baza podpowiedzi ma **własny katalog** na QNAP, obok bazy gięcia:

```
//192.168.13.6/baza/.data/sql_data/data/baza_giecia      <- baza sposobu gięcia (bez zmian)
//192.168.13.6/baza/.data/sql_data/data/baza_komentarzy  <- NOWY katalog: baza podpowiedzi + backupy/
```

Początkowo obie bazy leżały razem, co było ryzykowne: „Scal bazę" przegląda
katalog bazy gięcia, scala z niego pliki i odkłada resztę do `backupy/` —
plik `baza_komentarzy*.xlsx` mógł tam zostać wciągnięty albo zarchiwizowany.
**Problem został usunięty u źródła przez rozdzielenie katalogów**, a nie przez
liczenie na to, że filtr nazw działa poprawnie. Nie trzeba już niczego
sprawdzać w kodzie „Scal bazę" ani go zmieniać — po prostu nie ma dostępu
do drugiej bazy.

Konsekwencja dla Ciebie: w `docker-compose.yml` jest teraz **drugi wolumen
CIFS** (`qnap_baza_komentarzy` → `/mnt/baza_komentarzy`) i zmienna
`KATALOG_BAZY_KOMENTARZY=/mnt/baza_komentarzy`. Dane logowania do QNAP są te
same, więc `.env` nie wymaga nowych pól.

---

## ZASADA NADRZĘDNA

> **Instancja produkcyjna na 5210 ma działać nieprzerwanie.**
> Nową wersję stawiamy OBOK, na porcie **5211**, w **osobnym folderze**,
> jako osobny projekt Dockera. Dopiero po akceptacji użytkownika przenosimy
> ją na produkcję.

**Sama zmiana portu NIE wystarczy** — bez zmiany nazwy projektu Docker Compose
uznałby to za ten sam projekt i **podmienił kontener produkcyjny**. Nazwa jest
teraz parametrem: `docker-compose.yml` używa `${NAZWA_PROJEKTU:-aplikacja-giecie}`.
Brak tej zmiennej w starym `.env` jest bezpieczny — produkcja dostaje wartość
domyślną i zachowuje się jak dotąd.

---

## Środowisko (zweryfikowane z zewnątrz)

| co | wartość |
|---|---|
| serwer | `192.168.13.185`, użytkownik `administrator` |
| katalog projektów | `/home/administrator/Dokumenty/` (**potwierdź**) |
| `KATALOG_BAZY` w kontenerze | `/mnt/baza_giecia` (wolumen CIFS z QNAP) — potwierdzone na stronie głównej |
| `KATALOG_BAZY_KOMENTARZY` | `/mnt/baza_komentarzy` (NOWY, drugi wolumen CIFS) |
| baza elementów | `/app/aplikacja/dane/elementy1.xlsx` |
| QNAP | `192.168.13.6`, udział `baza`, podfolder `.data/sql_data/data/baza_giecia` |

Zanim zaczniesz, potwierdź układ:

```bash
docker compose ls
docker ps --format '{{.Names}}\t{{.Ports}}\t{{.Image}}'
```

## Baza danych — NIC nie kopiujesz

Baza podpowiedzi jest **już na QNAP**, we własnym katalogu:

```
//192.168.13.6/baza/.data/sql_data/data/baza_komentarzy/baza_komentarzy.xlsx   (~360 KB, 6332 pozycji)
//192.168.13.6/baza/.data/sql_data/data/baza_komentarzy/backupy/               (pusty, na przyszłe backupy)
```

Dane logowania do QNAP w `.env` **zostają bez zmian** — to ten sam udział
`baza`, tylko inny podfolder. Jedyne, co dochodzi, to drugi wolumen CIFS
w `docker-compose.yml` (jest już w wersji z QNAP).

Stara wersja na 5210 o tym katalogu nie wie — dlatego postawienie nowej
instancji jest dla niej całkowicie obojętne.

---

## Krok 1. Zabezpiecz kod z serwera i uzupełnij nim repozytorium

Kod z serwera jest **jedynym egzemplarzem** funkcji „Scal bazę". Najpierw kopia
zapasowa, potem zwrot do repo, żeby git wreszcie miał komplet.

```bash
cd /home/administrator/Dokumenty/aplikacja-giecie-docker      # ← potwierdzoną ścieżką
tar czf ~/backup-giecie-$(date +%F).tar.gz aplikacja tworzenie_bazy docker-compose.yml .env
```

Następnie **oddaj użytkownikowi bieżące `aplikacja/` i `tworzenie_bazy/`
z serwera** (scp/WinSCP na QNAP, do osobnego folderu np. `_z_serwera/`), żeby
dało się je wnieść do gita jako brakujący commit. Powiedz mu wprost, czego
brakuje w repo — co najmniej: trasa `/scal-baze` w `app.py`, jej logika
(prawdopodobnie `core/` lub bezpośrednio w `app.py`) i panel w
`templates/index.html`.

## Krok 2. Dołóż nową funkcjonalność do kodu z serwera

Źródło zmian (gałąź `komentarze-info-koop`):

```
\\QNAP-ENERGO\Projekty_INTEGRA\PLANOWANIE\AKTUALNE_PROJEKTY\PROJEKT_SPOSOB_GIECIA_full\PROJEKT_SPOSOB_GIECIA-home\
```

### 2a. Pliki CAŁKOWICIE NOWE — kopiuj wprost, nic nie nadpisują

| plik | rola |
|---|---|
| `aplikacja/core/podpowiedzi.py` | druga baza: filtr szumu, kanonizacja, nakładanie podpowiedzi |
| `aplikacja/core/wgrywanie_komentarzy.py` | moduł WGRAJ DO BAZY PODPOWIEDZI |
| `aplikacja/templates/wgranie_komentarzy.html` | ekran wyniku wgrania |
| `tworzenie_bazy/buduj_baze_komentarzy.py` | budowa bazy z wykazów (CLI) |

### 2b. Pliki do SCALENIA — NIE nadpisuj, dołóż fragmenty

To tu siedzi „Scal bazę". W każdym z nich zmiany są **wyłącznie dodatkami**;
niczego nie usuwaj.

**`aplikacja/app.py`**
1. do importów:
   ```python
   from core.podpowiedzi import znajdz_pliki_bazy as znajdz_pliki_bazy_komentarzy
   from core.wgrywanie_komentarzy import wgraj_do_bazy_komentarzy
   ```
2. w `strona_glowna()` — obok istniejącego `pliki_bazy`:
   ```python
   pliki_bazy_komentarzy = znajdz_pliki_bazy_komentarzy(config.KATALOG_BAZY)
   ```
   i do słownika `kontekst`: `"pliki_bazy_komentarzy": [p.name for p in pliki_bazy_komentarzy],`
3. nowa trasa `POST /wgraj-do-bazy-komentarzy` → `wgraj_do_bazy_komentarzy(...)`
   → `render_template("wgranie_komentarzy.html", raport=raport)`.
   Wzoruj się na istniejącej `/wgraj-do-bazy` (ta sama walidacja `przyjmij_upload`).

**`aplikacja/core/pipeline.py`**
1. `from . import podpowiedzi as m_podpowiedzi`
2. **przed** utworzeniem kolumny `Bezeichnung_Zlozenia` (ma zostać ostatnia):
   wyszukanie kolumn źródłowych + utworzenie 4 kolumn wynikowych
3. **przed** `wb.save(wynik)`: blok „KROK 7" nakładający podpowiedzi
4. do zwracanego raportu: klucze `podpowiedzi_*`

**`aplikacja/templates/index.html`** — dodaj panel „Wgraj do bazy podpowiedzi"
(**zostaw panel „Scal bazę"**) oraz wiersz w tabeli „Źródła danych" i listę
plików `baza_komentarzy*`.

**`aplikacja/templates/wynik.html`** — dodaj sekcję „Podpowiedzi: komentarze /
INFO / KOOP".

**`docker-compose.yml`** — dwie zmiany:
1. nazwa projektu jako zmienna: `${NAZWA_PROJEKTU:-aplikacja-giecie}`
   w `name:`, `image:` i `container_name:`,
2. **drugi wolumen CIFS dla bazy podpowiedzi** — dodaj do `volumes:` usługi
   `qnap_baza_komentarzy:/mnt/baza_komentarzy`, do `environment:`
   `KATALOG_BAZY_KOMENTARZY=/mnt/baza_komentarzy`, a na dole definicję
   wolumenu wskazującą `//${QNAP_IP}/baza/.data/sql_data/data/baza_komentarzy`
   (skopiuj blok `qnap_baza_giecia` i podmień ostatni człon ścieżki).

Jeśli serwerowy compose różni się od tego z QNAP czymś więcej — **zachowaj
wersję serwerową** i wprowadź tylko te dwie zmiany.

> ⚠️ **Twarda zależność — najczęstsza przyczyna „aplikacja nie wstaje":**
> `core/wgrywanie_komentarzy.py` importuje `tworzenie_bazy/buduj_baze_komentarzy.py`
> **na poziomie modułu**, a `app.py` importuje `wgrywanie_komentarzy`. Brak tego
> pliku = `ImportError` przy starcie kontenera.

Kontrola składni przed budowaniem:

```bash
python3 -m py_compile aplikacja/app.py aplikacja/config.py aplikacja/core/*.py tworzenie_bazy/*.py
```

## Krok 3. Instancja testowa na 5211 (osobny folder)

```bash
cd /home/administrator/Dokumenty
cp -r aplikacja-giecie-docker aplikacja-giecie-docker-5211
cd aplikacja-giecie-docker-5211
# tu wgraj scalony kod z kroku 2 (aplikacja/ + tworzenie_bazy/)
# ./data i .env zostają — .env ma już działające dane QNAP
```

W `.env` ustaw **oba** pola:

```
PORT=5211
NAZWA_PROJEKTU=aplikacja-giecie-5211
```

Sprawdź, że `.env` nie ma znaków CR (`\r` psuje hasło do QNAP i CIFS nie zamontuje):

```bash
grep -c $'\r' .env      # ma być 0
```

Start:

```bash
docker compose up -d --build
docker compose ps
docker compose logs -f giecie      # do pierwszego czystego startu
```

## Krok 4. Weryfikacja — 6 punktów

1. **Produkcja żyje:** `curl -s -o /dev/null -w '%{http_code}\n' http://localhost:5210/` → `200`,
   a `docker ps` pokazuje **dwa** kontenery.
2. **Nowa wersja odpowiada:** to samo na `:5211` → `200`.
3. **„Scal bazę" NIE ZNIKŁO** — to jest cel tej instrukcji:
   ```bash
   curl -s http://localhost:5211/ | grep -c 'scal-baze'     # ma być >= 1
   ```
4. **Widzi obie bazy — z DWÓCH osobnych katalogów:**
   ```bash
   curl -s http://localhost:5211/ | grep -o 'baza_[a-z_]*\.xlsx' | sort -u
   docker compose exec giecie ls -la /mnt/baza_giecia /mnt/baza_komentarzy
   ```
   Muszą być i `baza_sposobu_giecia*`, i `baza_komentarzy.xlsx`. Gdy brakuje
   tej drugiej, najczęstsza przyczyna to niezamontowany drugi wolumen CIFS
   (`/mnt/baza_komentarzy` pusty) — sprawdź `docker compose logs giecie`
   i `dmesg | tail`.
5. **Analiza działa:** wgraj przez UI wykaz `.xlsx/.xlsm`. W raporcie ma być
   sekcja „Podpowiedzi: komentarze / INFO / KOOP" z niezerowymi liczbami,
   a w pobranym pliku 4 nowe kolumny: `propozycja komentarze dla technologów`,
   `propozycja INFO`, `propozycja KOOP/USŁUGA`, `propozycja_uwagi`.
6. **Nic nie jest nadpisywane:** w pobranym wyniku oryginalne kolumny technologa
   (`KOMENTARZE DLA TECHONLOOW` / `Komentarz dla technologów`, `INFO`,
   `KOOP/USŁUGA`) muszą być **identyczne jak w pliku wejściowym**. Wymóg twardy —
   podpowiedzi trafiają wyłącznie do kolumn `propozycja ...`.

## Krok 5. Przeniesienie na produkcję — dopiero po akceptacji użytkownika

**Zapytaj, zanim ruszysz produkcję.** Potem:

```bash
cd /home/administrator/Dokumenty/aplikacja-giecie-docker
docker compose down                   # krótka przerwa
# podmień aplikacja/ + tworzenie_bazy/ na scalony kod; NIE ruszaj ./data ani .env
docker compose up -d --build
```

W produkcyjnym `.env` **nie dodawaj** `NAZWA_PROJEKTU` — wartość domyślna
zachowa dotychczasową nazwę kontenera. Instancję testową kasujesz na końcu:

```bash
cd ../aplikacja-giecie-docker-5211 && docker compose down -v
cd .. && rm -rf aplikacja-giecie-docker-5211
```

(`down -v` usuwa tylko definicję wolumenu CIFS w Dockerze — **danych na QNAP nie
dotyka**.)

## Wycofanie zmiany

Masz archiwum z kroku 1 (`~/backup-giecie-<data>.tar.gz`) — rozpakuj je do
katalogu produkcyjnego i `docker compose up -d --build`. Baza na QNAP jest
niezależna od kodu, więc powrót do starej wersji niczego w danych nie psuje;
stara wersja po prostu ignoruje `baza_komentarzy*.xlsx`.

## Pułapki (sprawdzone, nie teoretyczne)

- **Kod na serwerze ≠ kod w repo** — patrz sekcja o „Scal bazę". Zawsze
  porównaj, zanim nadpiszesz.
- **CRLF w `.env`** → hasło QNAP z końcowym `\r` → CIFS nie montuje. Pliki
  z QNAP mają LF (zweryfikowane przed wysyłką), ale po edycji na Windows
  sprawdź ponownie.
- **Pliki z kropką** (`.env`, `.env.example`, `.dockerignore`) bywają ukrywane
  przez Sambę/QNAP przy kopiowaniu — sprawdzaj `ls -la`, nie `ls`.
- **`scp` gubi bit +x** — installer uruchamiaj przez `sudo bash install_ubuntu.sh`.
- **Zmiana hasła w `.env`** wymaga odtworzenia wolumenu:
  `docker compose down -v && docker compose up -d`.
- **Nazwa NetBIOS w CIFS nie działa** — zawsze IP `192.168.13.6`.
- **Duży wykaz = kilkanaście sekund analizy.** Gunicorn ma `--timeout 180`;
  gdyby nie starczyło, zwiększ w `Dockerfile` i przebuduj.

## Czego NIE robić

- **Nie nadpisywać kodu serwera kodem z QNAP w całości** — zniknie „Scal bazę".
- Nie uruchamiać `/przenies-python-na-ubuntu` (paczka Docker już istnieje).
- Nie nadpisywać `./data/` ani `.env` w instancji produkcyjnej.
- Nie usuwać `aplikacja/baza/baza_sposobu_giecia.xlsx` z obrazu — to schemat
  kolumn wymagany przez moduł WGRAJ DO BAZY.
- Nie kopiować bazy podpowiedzi na dysk serwera — ma zostać na QNAP, żeby obie
  instancje i przyszłe wgrania widziały jeden komplet danych.
- **Nie łączyć z powrotem katalogów obu baz** — rozdzielenie jest jedyną
  rzeczą, która chroni bazę podpowiedzi przed funkcją „Scal bazę".
