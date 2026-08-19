# CLAUDE.md — katalog `aplikacja/`

Wskazówki dla Claude Code przy pracy **w tym katalogu**. Uzupełnia
`../CLAUDE.md` (mechanika pipeline) — tutaj skupiamy się na aplikacji jako
**samodzielnej jednostce wdrożeniowej**.

## Najważniejsza zasada: `aplikacja/` = samodzielna paczka

Ten katalog to **wersja robocza (dev)**. Wersja Docker na serwer Ubuntu już
istnieje: **`../aplikacja-giecie-docker/`** (kod 1:1). **Zmiany robimy TU**,
testujemy (`python app.py`), a potem **przenosimy kod** do wersji Docker:
```
aplikacja/*                              -> ../aplikacja-giecie-docker/aplikacja/
../tworzenie_bazy/buduj_baze.py          -> ../aplikacja-giecie-docker/tworzenie_bazy/
../tworzenie_bazy/buduj_baze_komentarzy.py -> ../aplikacja-giecie-docker/tworzenie_bazy/
```
(przenosisz sam KOD; `data/` w folderze docker zostaje). Potem na serwerze
`docker compose up -d --build`. Docelowe wdrożenie: skill `/przenies-python-na-ubuntu`.

Ten katalog ma trafić na Docker/Ubuntu jako paczka `aplikacja-giecie-docker` —
i to **tylko on** (+ `tworzenie_bazy/buduj_baze.py`), bez reszty repo. Dlatego:

> **Aplikacja w czasie działania NIE MOŻE zależeć od niczego spoza `aplikacja/`.**
> Żadnych `../tworzenie_bazy`, `../przyklady`, `../listy_robocze`, absolutnych
> ścieżek Windows/UNC. Wszystko, czego app potrzebuje, leży pod `aplikacja/`
> albo przychodzi ze **zmiennej środowiskowej**.

### Stan samowystarczalności (aktualny)

| Zasób | Ścieżka (domyślna) | Env | Docker |
|---|---|---|---|
| Katalog bazy gięcia | `aplikacja/baza/` | `KATALOG_BAZY` | wolumen **zapisywalny** (WGRAJ DO BAZY pisze tu) |
| Katalog bazy podpowiedzi | `aplikacja/baza_komentarzy/` | `KATALOG_BAZY_KOMENTARZY` | **osobny** wolumen zapisywalny |
| Baza elementów | `aplikacja/dane/elementy1.xlsx` | `SCIEZKA_ELEMENTY` | w obrazie lub wolumen |
| Uploady | `aplikacja/uploads/` | `FOLDER_UPLOAD` | wolumen zapisywalny |
| Wyniki | `aplikacja/wyniki/` | `FOLDER_WYNIKI` | wolumen zapisywalny |

`app.py` przekazuje do pipeline `sciezka_bazy=config.KATALOG_BAZY`, więc analiza
webowa używa **`aplikacja/baza/`** (wewnątrz paczki) — to jest OK dla Dockera.

> ⚠️ **Zależność od `../tworzenie_bazy/` (twarda!):** `core/wgrywanie.py`
> ORAZ `core/wgrywanie_komentarzy.py` **na poziomie modułu** robią
> `sys.path.insert(../tworzenie_bazy)` i `from buduj_baze[_komentarzy] import ...`,
> a te wracają do `aplikacja/core/*`.
> Ponieważ `app.py` importuje oba moduły, **brak któregokolwiek z plików
> `tworzenie_bazy/buduj_baze.py`, `tworzenie_bazy/buduj_baze_komentarzy.py`
> = app w ogóle nie wstaje (ImportError przy starcie)**. Dlatego wersja Docker
> MUSI zawierać OBA pliki obok `aplikacja/` (odtworzony
> układ repo — patrz `../aplikacja-giecie-docker/`). Dodatkowo `pipeline.py` ma
> `DOMYSLNA_BAZA = KATALOG_PROJEKTU / "tworzenie_bazy"` — używane tylko przez CLI
> (`python -m core.pipeline` bez `sciezka_bazy`); serwer WWW podaje
> `sciezka_bazy=config.KATALOG_BAZY`, więc go nie dotyczy.

## Linki i pobieranie (ważne dla Ubuntu/reverse-proxy)

- **Zawsze `url_for(...)` w szablonach**, nigdy zaszytych `http://localhost:5210/...`.
  `url_for` daje adresy **host-względne** — działają za dowolnym hostem/portem
  serwera Ubuntu i za prefiksem reverse-proxy. Downloady idą przez
  `send_from_directory(<folder z config>, nazwa, as_attachment=True)`.
- Trasy pobierania:
  - `/pobierz/<nazwa>` → z `FOLDER_WYNIKI` (wynik analizy),
  - `/pobierz-baze/<nazwa>` → z `KATALOG_BAZY` (pliki bazy; linki listowane na
    stronie głównej z `pliki_bazy`).
- Nazwy plików mają polskie znaki/spacje — trasy używają `<path:nazwa>`, a nazwy
  do zapisu czyścimy `oczysc_nazwe()` (NIE `secure_filename` — wycina PL znaki).

## Konfiguracja przez env (`config.py`)

Wszystkie stałe nadpisywalne z `os.environ`: `PORT` (5210), `HOST` (0.0.0.0),
`DEBUG`, `MAX_CONTENT_LENGTH`, `KATALOG_BAZY`, **`KATALOG_BAZY_KOMENTARZY`**,
`SCIEZKA_ELEMENTY`, `FOLDER_UPLOAD`, `FOLDER_WYNIKI`. Pod Dockera:
**`DEBUG=false`**, `HOST=0.0.0.0`, port z env; ścieżki na wolumeny
(dwa osobne wolumeny CIFS dla dwóch baz).

## Wdrożenie na Docker/Ubuntu (plan)

1. Skill `przenies-python-na-ubuntu` → utworzy `aplikacja-giecie-docker/`
   (Dockerfile, docker-compose.yml, .env.example, install_ubuntu.sh, README).
   Kopiujemy **tylko zawartość `aplikacja/`**.
2. **Serwer produkcyjny:** nie `app.run()` (dev/debug), tylko WSGI, np.
   `gunicorn -b 0.0.0.0:5210 app:app`. `if __name__ == "__main__"` zostaje na dev.
3. **Wolumeny zapisywalne** (dane muszą przeżyć restart kontenera):
   `baza/` (WGRAJ DO BAZY + `backupy/`), `uploads/`, `wyniki/`. `dane/elementy1.xlsx`
   może być w obrazie (read-only) lub wolumen.
4. `requirements.txt` — dołóż `gunicorn` na produkcję.
5. Sanity po wdrożeniu: strona główna pokazuje pliki bazy jako **klikalne linki**,
   `/pobierz-baze/...` zwraca plik, analiza zwraca wynik i `/pobierz/...` działa.

## Struktura katalogu

```
app.py            # trasy: / , /analiza , /wgraj-do-bazy , /wgraj-do-bazy-komentarzy ,
                  #        /pobierz/<> , /pobierz-baze/<>
config.py         # ścieżki + ustawienia (env-nadpisywalne)
core/             # logika pipeline (opis w ../CLAUDE.md)
templates/        # index, wynik, wgranie, wgranie_komentarzy, blad — używają url_for
static/styl.css   # ciemny styl (teal #14b8a6, zero border-radius, bez CDN)
dane/elementy1.xlsx   # baza elementów (wymagany wsad)
baza/             # baza sposobu gięcia (baza_sposobu_giecia*.xlsx); backupy/ pomijane
baza_komentarzy/  # baza podpowiedzi (baza_komentarzy*.xlsx) — OSOBNY katalog,
                  # patrz baza_komentarzy/README.md (dlaczego nie razem)
uploads/ wyniki/  # runtime (ignorowane w git)
```

## Konwencje

- Wszystko **po polsku** (UI, kod, komentarze).
- `core/` to biblioteka: **bez `print`/`input`**, testowalna osobno.
- Wynik zawsze KOPIA wykazu (`shutil.copy2`, `keep_vba` dla `.xlsm`); oryginał
  nietknięty. Analizowana **tylko pierwsza karta**.
- Zmiana składni/importów: `python -m py_compile app.py config.py core/*.py`.
  Serwer testowo z env `DEBUG=false`; nie zostawiaj wiszącego procesu na 5210.
