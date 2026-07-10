# PROJEKT: ANALIZA_PRAWE_LEWE — baza sposobów gięcia

## Cel
Aplikacja Flask, która dla danego rysunku (pozycji) podpowiada sposób gięcia
(prawe/lewe) na podstawie bazy zbudowanej z historycznych wykazów materiałowych,
oraz pozwala oznaczać pozycje jako sprawdzone i dogrywać nowe wpisy.

## Dane źródłowe
Wykazy materiałowe (listy robocze) z lat 2025 i 2026:
`\\QNAP-ENERGO\Projekty_INTEGRA\PLANOWANIE\POMYSŁY\UWAGI_DLA_TECHNOLOGÓW\PROJEKT_ANALIZA_PRAWE_LEWE\listy_robocze`

Uwagi:
- rok 2025 — komplet, rok 2026 — jeszcze niepełny, będzie dosyłany
- baza musi obsługiwać dogrywanie nowych pozycji bez pełnego przebudowywania
  (import przyrostowy + deduplikacja po identyfikatorze pozycji/rysunku)

## Etap 0 — analiza danych (WYKONAJ NAJPIERW, przed pisaniem aplikacji)
1. Przeskanuj folder `listy_robocze`, wypisz formaty plików, ilość, nazewnictwo.
2. Otwórz kilka reprezentatywnych wykazów i zmapuj kolumny: gdzie jest numer
   rysunku/pozycji, nazwa, materiał, grubość, informacja o gięciu (prawe/lewe).
3. Zaproponuj schemat bazy SQLite i regułę deduplikacji.
4. Pokaż mi wyniki analizy i schemat DO AKCEPTACJI zanim ruszysz dalej.

## Etap 1 — import
- Skrypt `import_wykazy.py`: skanuje folder, parsuje wykazy (openpyxl),
  ładuje do SQLite, loguje pominięte/zdublowane/nieparsowalne pozycje.
- Import wielokrotnego użytku (idempotentny) — ponowne uruchomienie na tym
  samym folderze nie tworzy duplikatów.

## Etap 2 — aplikacja Flask
- Wyszukiwanie po numerze rysunku/pozycji → wynik: proponowany sposób gięcia
  + historia wystąpień (z jakich zleceń/wykazów pochodzi wpis).
- Flaga "sprawdzone": technolog oznacza pozycję jako zweryfikowaną,
  z datą i możliwością cofnięcia. Pozycje sprawdzone wyraźnie oznaczone w UI.
- Widok listy: filtrowanie sprawdzone/niesprawdzone, po roku, po materiale.

## Etap 3 — moduł dokumentacji (dla pozycji spoza bazy)
- Jeżeli pozycji nie ma w bazie: widok do szybkiego przeglądania dokumentacji
  (podgląd plików z podanego folderu) + formularz dopisania pozycji do wykazu
  bezpośrednio z tego widoku (numer, sposób gięcia, uwagi).
- Funkcja kopiowania dokumentacji do folderu roboczego projektu.

## Środowisko i konwencje
- Windows, ścieżki sieciowe QNAP (UNC) — obsłuż je poprawnie (pathlib, raw strings).
- Stack: Flask + SQLite + openpyxl, front bez build stepu (czysty HTML/JS lub Alpine.js).
- UI w stylu moich narzędzi wewnętrznych: ciemny near-black + teal, gęsty layout,
  font 13px, tabele enterprise (jak VACA_KOSZTY).
- Interfejs i komunikaty po polsku.
- Struktura projektu z CLAUDE.md opisującym architekturę i decyzje.

## Zasady pracy
- Zatrzymuj się po każdym etapie do mojej akceptacji.
- Nie zgaduj struktury wykazów — wszystko wyprowadź z realnych plików w Etapie 0.
- Loguj wszystko co niejednoznaczne (np. pozycja występuje w bazie z dwoma
  różnymi sposobami gięcia) — takie konflikty pokazuj w UI jako "do decyzji".