# SPOSÓB GIĘCIA — aplikacja webowa

Aplikacja Flask do analizy wykazu materiałowego pod kątem wykrywania sposobu
gięcia blach. Użytkownik przesyła wykaz Excel, aplikacja przepuszcza go przez
pipeline (`core/pipeline.py`) i zwraca KOPIĘ wykazu wzbogaconą o propozycje wraz
z raportem analizy.

## Uruchomienie

Wymagany Python 3.13 (Windows).

```
pip install -r requirements.txt
python app.py
```

Aplikacja wystartuje pod adresem: http://localhost:5210

## Format wejścia

- Plik Excel: `.xlsx` lub `.xlsm`.
- Czytana jest wyłącznie **pierwsza karta** arkusza.
- Wymagane kolumny: `Zeinr`, `Stufe`, `Posn`, `Material`, `ZEF`, `ZEV`,
  `Bezeichnung...` (opis).
- Kolumna `ZAKUPY` jest opcjonalna.

Jeśli brakuje wymaganej kolumny (np. `Zeinr`), pipeline zgłasza wyjątek, a
aplikacja pokazuje stronę błędu z komunikatem.

## Źródła danych

- Baza sposobu gięcia: KATALOG `baza/` (w folderze aplikacji) — czytane są
  WSZYSTKIE pliki z jego wierzchu, których nazwa zaczyna się od
  `baza_sposobu_giecia` (np. `baza_sposobu_giecia_v3.xlsx`,
  `baza_sposobu_giecia_2025.xlsx`, `baza_sposobu_giecia_wgranie_10072026.xlsx`).
  Podfoldery są pomijane — tam żyją backupy (folder `backupy/`, pliki
  z przedrostkiem `backup_`, więc na pewno nie zostaną odczytane).
  Przy zdublowanym kluczu (Nazwa, Material_Zlozenia) wygrywa wpis
  z najnowszego pliku (mtime). Katalog można nadpisać zmienną środowiskową
  `KATALOG_BAZY`. Szczegóły: `baza/README.md`.
- Baza elementów: `dane/elementy1.xlsx`

Ścieżki te są wyświetlane na stronie głównej (wraz z listą znalezionych
plików bazy) i przekazywane do pipeline'u.

## Moduł WGRAJ DO BAZY

Drugi formularz na stronie głównej (`POST /wgraj-do-bazy`). Przyjmuje plik
wsadowy — przerobiony wykaz z wierszami BLACHA i wypełnioną kolumną
`sposób gięcia` — i buduje z niego nowy plik bazy:

- zapis do `baza/baza_sposobu_giecia_wgranie_<DDMMRRRR>.xlsx`
  (data na końcu; przy kolizji nazwy przyrostek `_2`, `_3`, ...),
- plik od razu jest widziany przez analizę (przeszukiwanie katalogu bazy),
- plik wsadowy pozostaje NIETKNIĘTY (odczyt data_only),
- raport wgrania: wpisów zapisanych / nowych / już znanych / konfliktów
  z istniejącą bazą + uwagi (konflikty wypisane po kluczu),
- gdy plik wsadowy nie zawiera żadnego wpisu, plik bazy nie powstaje,
- logika zbierania wpisów współdzielona z CLI
  `../tworzenie_bazy/buduj_baze.py` (moduł `core/wgrywanie.py`).

## Wynik analizy

### Raport (na stronie wyniku)

- Wierszy w wykazie
- Złożenia
- Blachy
- Dopasowane propozycje
- Technologia z gięciem (G/GS/GSO)
- Sprawdzone z bazy
- Do sprawdzenia (rysunek)
- Bez propozycji
- Lista uwag oraz czas przetwarzania

### Plik wynikowy

Plik wynikowy to **KOPIA** wykazu (oryginał pozostaje nietknięty), zapisywana w
folderze `wyniki/` pod nazwą `<nazwa>_SPOSOB_GIECIA<rozszerzenie>` (przy kolizji
dodawany jest przyrostek `_2`, `_3`, ...). Kopia zawiera dodatkowe kolumny:

- Nazwa
- propozycja
- propozycja_technologii
- Material_Zlozenia
- sposób gięcia — PRZELICZONY z kodu P/L/PL i BIEŻĄCEJ ilości wykazu
  (ILOŚĆ DO WYKONANIA, a gdy jej brak — Anz.):
  `P → <ilość> x jak pokazano`, `L → <ilość> x lustrzane odbicie`,
  `PL → <ilość/2> x jak pokazano, <ilość/2> x lustrzane odbicie`
- DODATKOWA KOLUMNA — kod kierunku P/L/PL
- sprawdzenie (status)
- PL_z_propozycji
- kierunek_wg_zlozenia
- uwagi_giecia
- sposób gięcia_z_bazy — opis WPROST z bazy (stare ilości, referencja);
  tworzona tuż przed Bezeichnung_Zlozenia
- Bezeichnung_Zlozenia (celowo ostatnia — długi tekst nie zasłania wyników)

Uwaga: kolumna „Gięcie" NIE jest już wypełniana — kod trafia do „DODATKOWA
KOLUMNA", a „sposób gięcia" jest przeliczany (nie kopiowany z bazy).
- rozbicie propozycji (kolumny od BX)

Statusy w kolumnie `sprawdzenie`:

- **SPRAWDZONE (baza)** — trafienie w bazie po kluczu Nazwa + Material_Zlozenia
  (przy PL dodatkowo uwaga o podziale ilości na 2).
- **SPRAWDZONE (propozycja P/L)** — rysunek wielopozycyjny: ten sam Zeinr ma
  kilka pozycji, a pozycja określa stronę, więc końcówka P/L dopasowanej
  propozycji wyznacza kierunek (np. p3 = jak pokazano, p4 = lustro).
- **DO SPRAWDZENIA (rysunek)** — gięta (technologia G/GS/GSO) lub P/L
  w propozycji, ale bez rozstrzygnięcia z bazy.
- **BRAK PROPOZYCJI** — blacha bez dopasowania w elementy1.xlsx.

## Etapy planowane

- **Etap 2** — moduł „BRAK W BAZIE".
- **Etap 3** — budowa bazy z list roboczych: ZROBIONE — CLI
  `../tworzenie_bazy/buduj_baze.py` + moduł WGRAJ DO BAZY w aplikacji.

## Foldery robocze

- `uploads/` — przesłane wykazy (nazwa ze znacznikiem czasu).
- `wyniki/` — wygenerowane kopie z propozycjami (do pobrania).

Foldery są tworzone automatycznie przy starcie aplikacji.
