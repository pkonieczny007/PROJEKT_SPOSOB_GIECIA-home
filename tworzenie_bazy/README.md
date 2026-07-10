# tworzenie_bazy — narzędzia budowy bazy sposobu gięcia (Etap 3)

Od 2026-07-10 PLIKI BAZY mieszkają w `../aplikacja/baza/` (konwencja
katalogu, zawartość i stan — patrz `aplikacja/baza/README.md`).
Tutaj zostały NARZĘDZIA budowy oraz rejestr przetwarzania.

## Pliki

- `buduj_baze.py` — budowa bazy ze wskazanych, przerobionych list roboczych
  (`listy_robocze/`); z niego korzysta też moduł WGRAJ DO BAZY w aplikacji
  (`aplikacja/core/wgrywanie.py`). Domyślny wynik i schemat kolumn
  (`baza_sposobu_giecia.xlsx`) — w `aplikacja/baza/`.
- `buduj_baze_zbiorczo.py` — zbiorcza budowa z całego ROCZNIKA list
  roboczych, od najwyższego numeru zlecenia w dół (nowsza lista wygrywa
  przy zdublowanym kluczu); problematyczne wykazy pomija i jedzie dalej.
- `przetwarzanie_wykazow.xlsx` — rejestr przetwarzania prowadzony na
  bieżąco przez narzędzie zbiorcze: rok | wykaz | status | wpisów | uwagi
  ("niezrobione" czerwoną czcionką); kolejne uruchomienia dopisują wiersze.

## Użycie

```
python buduj_baze.py "lista1.xlsx" ["lista2.xlsm" ...] [--wynik plik.xlsx]
python buduj_baze_zbiorczo.py 2026 [--wynik ...] [--rejestr ...] [--listy ...]
```

## Mechanika

Z pierwszej karty każdej listy zbierane są wiersze, gdzie ZAKUPY = BLACHA
i kolumna `sposób gięcia` jest wypełniona (ręczna praca technologa):

- `Nazwa` = `Zeinr_pPosn` (jak w `aplikacja/core/propozycje.py`),
- `Material_Zlozenia` / `Bezeichnung_Zlozenia` — wypełnianie w dół od
  ostatniego wiersza ZŁOŻENIE (jak `aplikacja/core/zlozenia_kontekst.py`);
  brakujące oznaczenia ZŁOŻENIE/BLACHA są uzupełniane w pamięci regułami
  aplikacji (`core/zakupy.py`), pliki źródłowe pozostają nietknięte,
- `baza_sposobu_giecia` — kod P/L/PL z `core.baza.normalizuj_kierunek`
  ("1 x lustro" → L, "2 x jak pokazano" → P, "1 x jak pokazano, 1 x lustro"
  → PL; łapie literówki: xlustro, pokaznao, lujstrzane odbicie, poa+kazano).

Wpisy scalane są po kluczu bazy `(Nazwa, Material_Zlozenia)` — pierwszy
wygrywa (ta sama zasada co `core.baza.wczytaj_baze`). Zdublowane klucze
z RÓŻNYM kodem są wypisywane jako KONFLIKT w konsoli i arkuszu `raport`
pliku wynikowego.

## Historia budowy

- **v2** (2026-07-10): listy 2026__51+52 → 97 kluczy; zawarta w v3,
  odłożona do `aplikacja/baza/backupy/backup_baza_sposobu_giecia_v2.xlsx`.
- **v3 = rocznik 2026** (2026-07-10): 46 list, zrobione 45, niezrobione 1
  (2026__36 — brak kolumny "sposób gięcia"). **691 kluczy** (P=304, L=300,
  PL=87), 15 linii konfliktów (~6 rysunków, m.in. 42016_p1/SL042016: raz P,
  w innych listach PL) — szczegóły w arkuszu `raport` pliku v3.
- **rocznik 2025** (2026-07-10): 64 listy, zrobione 60, niezrobione 4
  (2025__46 — brak nagłówka Zeinr; 2025__15, 11, 10 — brak kolumny
  "sposób gięcia"). **588 kluczy**, 24 konflikty (arkusz `raport`).
  3 literówki bez kodu uzupełnione po rozszerzeniu normalizatora.

Znany przypadek graniczny: `SL10600406_p1 / SL10600406` (TREPPENWANGE) —
to samo złożenie gięte raz L, raz P w różnych przenośnikach; klucz bazy
tego nie rozróżnia (w bazie zostało L).
