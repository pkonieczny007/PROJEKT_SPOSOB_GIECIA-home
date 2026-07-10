# Plan etapów — aplikacja Flask „SPOSÓB GIĘCIA"

## Etap 1 — PROTOTYP (teraz)

Cel: działająca aplikacja do testów — wgraj wykaz → analiza → pobierz wynik.

Przepływ analizy (wg `prompty/opis tworzenia wartosci` + nasze testy):

1. **ZAKUPY** — wykrycie istniejących `ZŁOŻENIE`/`BLACHA` (warianty pisowni,
   wielkość liter bez znaczenia); puste komórki uzupełniane regułami z testów:
   złożenia R1 (pierwszy Zeinr), R2 (ZEF/ZEV), R3 (dzieci wg Stufe),
   blachy: `Bezeichnung` zaczyna się od `BLECH`.
2. **Propozycje** — dla blach `Nazwa = Zeinr_pPosn`; dopasowanie do
   `elementy1.xlsx` po kolumnie `Referencja` (regex jak w skrypcie
   INTEGRA 3.0.0), wynik `Referencja1` → kolumna `propozycja`;
   rozbicie propozycji po `_` od kolumny **BX** (gdy zajęta — w prawo);
   kolumna `propozycja_technologii` = 6. część rozbicia
   (gięcie mają: `G`, `GS`, `GSO`).
3. **Material_Zlozenia / Bezeichnung_Zlozenia** — z wiersza złożenia,
   wypełniane w dół do następnego złożenia.
4. **Prawe/lewe** — `_P_`/`_L_` w propozycji → do sprawdzenia rysunku;
   kierunek wg złożenia: `Zeinr == Material_Zlozenia` → „jak pokazano",
   różne → „lustro".
5. **Baza sposobu gięcia** — klucz dopasowania: **`Nazwa` + `Material_Zlozenia`**
   (tak zbudowana jest `tworzenie_bazy/baza_sposobu_giecia.xlsx`);
   przeniesienie `sposób gięcia` (tekst) i `baza_sposobu_giecia` (P/L/PL,
   z normalizacją wariantów: lustro/lustrzane/lewy → L itd.).
6. **Przypadek PL** — uwaga o podziale ilości /2 (prawe+lewe).

Kolumny wynikowe (zgodne z przykładem `przyklady/Przykald-45677205...`):
`Nazwa`, `propozycja`, `propozycja_technologii`, `Material_Zlozenia`,
`Bezeichnung_Zlozenia`, `sposób gięcia`, `Gięcie` (kod P/L/PL),
`sprawdzenie` (status), `PL_z_propozycji`, `kierunek_wg_zlozenia`,
`uwagi_giecia` + rozbicie od BX. Wynik = KOPIA wykazu (oryginał nietknięty).

Podział pracy (agenci):
- **FABLE** (planowanie/logika): architektura, moduły propozycji,
  kontekstu złożeń, prawych/lewych, bazy, pipeline, integracja, testy.
- **OPUS** (pisanie/powtarzalne): szkielet Flask + UI + README,
  port detekcji ZŁOŻENIE/BLACHA z naszych skryptów do modułów core.

Struktura:
```
aplikacja/
  app.py  config.py  requirements.txt  README.md
  templates/  static/  uploads/  wyniki/  dane/elementy1.xlsx
  core/ wykaz.py zakupy.py propozycje.py zlozenia_kontekst.py
        prawe_lewe.py baza.py pipeline.py
```

## Etap 2 — moduł „BRAK W BAZIE" + poprawki po testach

- Lista pozycji bez trafienia w bazie (status `DO SPRAWDZENIA`),
  szybki podgląd/wpis sposobu gięcia w przeglądarce,
  dogranie zatwierdzonych pozycji do bazy (append, bez nadpisywania).
- Poprawki mechaniki po testach prototypu na realnych wykazach.

## Etap 3 — TWORZENIE BAZY z `listy_robocze` (na koniec, zgodnie z decyzją)

- Masowe przetworzenie ~120 list roboczych (2025 komplet, 2026 dogrywane),
  ekstrakcja pozycji z wypełnionym `sposób gięcia` → dogrywanie do bazy
  z obsługą duplikatów (klucz `Nazwa` + `Material_Zlozenia`).
- Tryb dogrywania pojedynczego wykazu przez UI.
