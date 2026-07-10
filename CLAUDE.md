# CLAUDE.md

Wskazówki dla Claude Code przy pracy w tym repozytorium.

## Czym jest projekt

Aplikacja **„SPOSÓB GIĘCIA"** (Flask) — na podstawie wgranego **wykazu
materiałowego** (lista SAP, `.xlsx`/`.xlsm`) dopasowuje pozycje blaszane do
bazy i generuje **propozycję sposobu gięcia** (prawe/lewe/lustro). Rdzeń to
skrypt Pythona; frontend jest minimalny (wgraj → analizuj → pobierz).

Dwa tryby żyjące obok siebie:
1. **UŻYCIE** — wykaz → propozycje sposobu gięcia (główny przepływ).
2. **TWORZENIE BAZY** — z przerobionych wykazów (z ręcznie wypełnionym
   „sposób gięcia") budujemy/dogrywamy bazę do wyszukiwania.

Cała komunikacja, kod i komentarze **po polsku**.

## Dwie wersje aplikacji (WAŻNE — workflow zmian)

Aplikacja żyje w **dwóch** miejscach:
- **`aplikacja/`** — wersja robocza (Windows, dev). **TU robimy wszystkie
  zmiany i testujemy** (`python app.py`).
- **`aplikacja-giecie-docker/`** — wersja Docker na serwer Ubuntu (kod 1:1).

**Zasada:** zmieniasz i testujesz w `aplikacja/`, a potem **przenosisz kod** do
`aplikacja-giecie-docker/` i przebudowujesz kontener:
```
aplikacja/*                     -> aplikacja-giecie-docker/aplikacja/
tworzenie_bazy/buduj_baze.py    -> aplikacja-giecie-docker/tworzenie_bazy/
```
(przenosisz sam KOD — `aplikacja-giecie-docker/data/` z bazą/wynikami zostaje).
Docelowe wdrożenie na Ubuntu robimy skillem **`/przenies-python-na-ubuntu`**.
Szczegóły wersji Docker: `aplikacja-giecie-docker/README.md`, wskazówki dla
edycji aplikacji: `aplikacja/CLAUDE.md`.

> Uwaga: `aplikacja/` NIE jest w pełni samodzielna — `core/wgrywanie.py`
> importuje `tworzenie_bazy/buduj_baze.py`, a ten wraca do `aplikacja/core/*`.
> Dlatego wersja Docker odtwarza układ repo (`/app/aplikacja` + `/app/tworzenie_bazy`
> obok siebie) i kod działa bez zmian.

## Struktura

```
aplikacja/               # aplikacja Flask (port 5210)
  app.py  config.py      # trasy + konfiguracja (ścieżki, port — nadpisywalne env)
  core/                  # logika (biblioteka, bez print/input, testowalna osobno)
    wykaz.py             #  pomocnicze: nagłówki, kolumny, tekst/liczby, Stufe
    zakupy.py            #  detekcja ZŁOŻENIE / BLACHA (reguły R1/R2/R3 + BLECH*)
    propozycje.py        #  Nazwa=Zeinr_pPosn, dopasowanie z elementy1.xlsx, rozbicie od BX
    zlozenia_kontekst.py #  Material_Zlozenia / Bezeichnung_Zlozenia (fill-down)
    prawe_lewe.py        #  P/L z propozycji, rysunek wielopozycyjny, kierunek wg złożenia
    baza.py              #  wczytanie bazy, przeliczenie „sposób gięcia", statusy
    pipeline.py          #  orkiestracja kroków 1-6 (CLI: python -m core.pipeline plik)
    wgrywanie.py         #  zbieranie wpisów do bazy (współdzielone z buduj_baze.py)
  templates/ static/     # proste UI (ciemny styl VACA/Integra)
  dane/elementy1.xlsx    # baza elementów do dopasowania (wymagany wsad, ~1,7 MB)
  uploads/ wyniki/       # runtime (IGNOROWANE w git)
tworzenie_bazy/          # Etap 3 — budowa bazy
  baza_sposobu_giecia*.xlsx   # pliki bazy (klucz: Nazwa + Material_Zlozenia)
  buduj_baze.py               # CLI scalające przerobione wykazy w bazę
  buduj_baze_zbiorczo.py
aplikacja-giecie-docker/ # wersja Docker (kod 1:1 z aplikacja/) — na serwer Ubuntu
  aplikacja/ tworzenie_bazy/   # kod (układ jak repo, żeby importy działały)
  data/                        # baza/dane/uploads/wyniki (bind mount, seed)
  Dockerfile docker-compose.yml install_ubuntu.sh README.md .env.example
listy_robocze/           # ~110 list roboczych (2025 komplet, 2026 dogrywane) — dane do bazy
przyklady/               # pliki testowe (Przykald-45677205 = ręczny wzorzec wyników)
przetworz_wsad.py        # wsadowe przetwarzanie rocznika (python przetworz_wsad.py 2026)
zlozenia_*.py            # samodzielne skrypty detekcji złożeń (geneza projektu)
REGULY_WYKRYWANIA_ZLOZEN.md  PLAN_ETAPOW.md
```

## Uruchamianie

```bash
# aplikacja webowa
cd aplikacja && pip install -r requirements.txt && python app.py   # http://localhost:5210

# pojedynczy wykaz bez UI
cd aplikacja && python -m core.pipeline "wykaz.xlsx" ["wynik.xlsx"]

# wsad całego rocznika (wynik do wyniki_v3/, status z czerwonym NIEZROBIONE)
python przetworz_wsad.py 2026
```

Trasy Flask: `/` (upload), `/analiza` (POST), `/wgraj-do-bazy` (POST),
`/pobierz/<nazwa>`, `/pobierz-baze/<nazwa>`.

## Mechanika (kroki pipeline — źródło prawdy: `prompty/opis tworzenia wartosci`)

1. **ZAKUPY** — uzupełnij puste komórki: `ZŁOŻENIE` (R1 pierwszy Zeinr, R2
   ZEF/ZEV, R3 dzieci wg Stufe) i `BLACHA` (Bezeichnung zaczyna się od `BLECH`).
   Istniejących wartości NIE nadpisujemy.
2. **Propozycje** — dla blach `Nazwa = Zeinr_pPosn`; dopasowanie do
   `elementy1.xlsx` (regex `re.escape(nazwa)+r"(?!\d)"` w kol. `Referencja`,
   wynik z `Referencja1`); rozbicie propozycji po `_` od kolumny **BX**;
   `propozycja_technologii` = 6. część (gięcie: `G`/`GS`/`GSO`).
3. **Kontekst złożeń** — `Material_Zlozenia` i `Bezeichnung_Zlozenia`
   przenoszone z wiersza złożenia w dół do następnego złożenia.
4. **Prawe/lewe** — część `P`/`L` w propozycji; **rysunek wielopozycyjny**
   (ten sam Zeinr, wiele pozycji p3/p4) → pozycja określa stronę, więc P/L
   jest wtedy pewne; inaczej kierunek z porównania `Zeinr` vs `Material_Zlozenia`.
5. **Baza** — klucz **(Nazwa, Material_Zlozenia)**; opis wpisujemy do
   `sposób gięcia_z_bazy`, a `sposób gięcia` **przeliczamy** z kodu + bieżącej
   ilości (`ILOŚĆ DO WYKONANIA`, a gdy brak — `Anz.`):
   `P → N x jak pokazano`, `L → N x lustrzane odbicie`,
   `PL → N/2 x jak pokazano, N/2 x lustrzane odbicie`.
6. **Status** (`sprawdzenie`): `SPRAWDZONE (baza)` > `SPRAWDZONE (propozycja P/L)`
   > `DO SPRAWDZENIA (rysunek)` > `BRAK PROPOZYCJI`. Kod P/L/PL trafia do
   kolumny `DODATKOWA KOLUMNA` (nie do „Gięcie").

## Konwencje i pułapki (WAŻNE)

- **Nie nadpisuj oryginałów** — wynik to zawsze KOPIA (`shutil.copy2`), makra
  `.xlsm` zachowywane (`keep_vba`).
- **Tylko pierwsza karta** wykazu jest analizowana.
- **Formuły w wykazie** — Zeinr/ilości bywają formułami (`=M2`). Pipeline na
  starcie utrwala je wartościami z cache Excela (`data_only=True`); formuła bez
  cache zostaje + uwaga w raporcie.
- **Puste wiersze** — wykazy mają tysiące pustych sformatowanych wierszy na
  końcu; licz wiersze po niepustym Zeinr/Material/Stufe, nie po `max_row`.
- **Kolumna `Nazwa`** — szukana z dokładną wielkością liter (`exact_case`),
  żeby nie trafić w roboczą `NAZWA` z formułami.
- **Kolejność kolumn wynikowych** działa dla surowych wykazów (kolumny
  tworzone od zera na końcu); plik `Przykald-` ma je wbudowane w środku.
- **Ground truth** przy zmianach detekcji: kolumna `ZAKUPY_OLD` w plikach
  testowych. Wzorzec ręcznych wyników: `przyklady/Przykald-45677205...`.

## Git

- Repo na `main`. `.gitignore` wyłącza runtime (`uploads/`, `wyniki/`,
  `wyniki_v3/`), `__pycache__`/`*.pyc`, logi, `tmp/`, blokady Excela `~$*`.
- `elementy1.xlsx` celowo zostaje w repo (wymagany wsad aplikacji).
- Commit/push tylko na wyraźną prośbę użytkownika.
