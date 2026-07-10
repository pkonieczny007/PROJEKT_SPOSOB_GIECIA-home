# PROMPT — Aplikacja „SPOSÓB GIĘCIA" (Flask)

> Wklej ten prompt agentowi (np. Claude Code) w folderze projektu, żeby zbudował aplikację.
> Powstał na podstawie `opis.md`. Miejsca oznaczone **[DO UZUPEŁNIENIA]** wymagają Twojej decyzji.

---

## Rola i cel

Jesteś inżynierem Pythona. Zbuduj aplikację **Flask**, która na podstawie wgranego wykazu
materiałowego **wyciąga z bazy sposób gięcia** i generuje **propozycje sposobu gięcia** dla
poszczególnych pozycji. Rdzeniem ma być skrypt Python; frontend ma być **prosty** — służy tylko
do **wgrania wykazu** i **pobrania wyniku**.

Aplikacja działa w dwóch trybach:
1. **TWORZENIE BAZY** — z list roboczych budujemy/rozbudowujemy bazę (plik Excel do wyszukiwania).
2. **UŻYCIE** — wgrywamy nowy wykaz, aplikacja dopasowuje pozycje do bazy i proponuje sposób gięcia.

---

## Wejście / wyjście

- **Format wejścia:** pliki Excel `.xlsx` oraz `.xlsm`.
- **UWAGA (krytyczne):** z wykazu odczytywana jest **tylko pierwsza karta (pierwszy arkusz)**.
- **Wyjście:** wykaz z dodanymi kolumnami propozycji sposobu gięcia + oznaczeniem pozycji
  sprawdzonych, do **pobrania** przez użytkownika (Excel).

---

## Tryb 1 — TWORZENIE BAZY

- Umożliw **wgrywanie wykazu** (list roboczych) przez ten sam prosty frontend.
- Python **przetwarza i normalizuje** dane z wykazu i **zapisuje je do pliku Excel** stanowiącego
  bazę do wyszukiwania.
- Zapewnij **dogrywanie nowych pozycji** do istniejącej bazy (append/upsert), bez nadpisywania
  wcześniejszych danych — z obsługą duplikatów.
- Źródło danych startowych (wykazy materiałowe z 2025 i 2026, w 2026 jeszcze niekompletne):
  `\\QNAP-ENERGO\Projekty_INTEGRA\PLANOWANIE\POMYSŁY\UWAGI_DLA_TECHNOLOGÓW\PROJEKT_ANALIZA_PRAWE_LEWE\listy_robocze`

## Tryb 2 — UŻYCIE (propozycje sposobu gięcia)

Przepływ:
1. Użytkownik **wgrywa wykaz** (podobnie jak w VACA wycena — patrz Referencje).
2. Aplikacja **odczytuje wykaz** (tylko pierwsza karta).
3. Dla każdej pozycji **dopasowuje ją do bazy** i **sprawdza rysunek**.
4. Generuje **propozycję sposobu gięcia** (logika wzorowana na istniejącym skrypcie propozycji —
   patrz Referencje).
5. **Oznacza pozycje sprawdzone**.
6. Użytkownik **pobiera** gotowy wykaz z propozycjami.

### Dopasowanie pozycji z bazą
Pozycje z wykazu są dopasowywane do bazy na podstawie:

> **[DO UZUPEŁNIENIA]** — w `opis.md` zdanie urywa się na „…na podstawie:". Podaj klucz
> dopasowania, np.: nazwa/oznaczenie, grubość, gatunek materiału, numer rysunku, numer pozycji.
> Do czasu ustalenia — zaimplementuj dopasowanie konfigurowalne (lista kolumn-kluczy w configu)
> i przygotuj miejsce na dopasowanie rozmyte/normalizację.

### Moduł „BRAK W BAZIE"
Jeżeli pozycji **nie ma w bazie**, podłącz moduł, który pozwala:
- **skopiować dokumentację** danej pozycji,
- **szybko przejrzeć rysunek**,
- **wpisać dane do wykazu** od razu podczas przeglądania,
- a następnie **dograć nową pozycję do bazy** (spięcie z Trybem 1).

---

## Wymagania techniczne

- **Backend:** Python + Flask. Logika ekstrakcji/propozycji jako osobny, wywoływalny **skrypt/moduł**
  (możliwy do uruchomienia również poza web UI).
- **Frontend:** minimalny (Flask + prosty HTML/formularz). Tylko: wgraj plik → uruchom → pobierz wynik.
  Bez rozbudowanego SPA.
- **Baza:** plik **Excel** (`.xlsx`) przechowywany w ustalonej lokalizacji, przeszukiwany przez aplikację.
- **Obsługa Excela:** `openpyxl`/`pandas` (czytanie `.xlsx` i `.xlsm`, zapis `.xlsx`).
- **Konfiguracja przez zmienne/config:** ścieżki (baza, upload, wyjście), nazwy kolumn-kluczy,
  nazwa/indeks pierwszego arkusza.
- **Odporność:** walidacja formatu pliku, czytelne komunikaty o błędach, brak utraty danych bazy
  przy dogrywaniu.

## Struktura pracy (oczekiwana)
1. Zaproponuj strukturę projektu (foldery, moduły, config) i **zapytaj o klucz dopasowania**
   z sekcji [DO UZUPEŁNIENIA] przed implementacją tej części.
2. Zaimplementuj Tryb 1 (budowa/dogrywanie bazy) i przetestuj na przykładowym wykazie.
3. Zaimplementuj Tryb 2 (upload → dopasowanie → propozycja → oznaczenie → download).
4. Dodaj moduł „brak w bazie".
5. Dostarcz krótkie README (jak uruchomić, gdzie leży baza, jaki format wejścia).

---

## Referencje (wzory istniejące — przeanalizuj przed pisaniem)

- **VACA — wzór uploadu wykazu i UX:**
  `\\QNAP-ENERGO\Technologia\Python\VACA - system wyceny i kosztów\VACA_projekt\VACA_KOSZTY`
- **Propozycje — wzór logiki propozycji:**
  `\\QNAP-ENERGO\Technologia\BAZA\POBIERANIE Z BAZY\PROJEKT-SPRAWDZANIE-W-BAZIE\wykaz_elementow_z_INTEGRA_3.0.0_PROPOZYCJA_p1(niep12)_wykaz_elementy1.py`
- **Źródło list roboczych (dane do bazy):**
  `\\QNAP-ENERGO\Projekty_INTEGRA\PLANOWANIE\POMYSŁY\UWAGI_DLA_TECHNOLOGÓW\PROJEKT_ANALIZA_PRAWE_LEWE\listy_robocze`

## Ograniczenia i uwagi
- **Tylko pierwsza karta** wykazu jest czytana.
- Baza 2026 jest jeszcze niekompletna — projektuj z założeniem stałego dogrywania pozycji.
- Nie nadpisuj oryginalnych wykazów ani bazy „w miejscu" bez kopii/backupu.
