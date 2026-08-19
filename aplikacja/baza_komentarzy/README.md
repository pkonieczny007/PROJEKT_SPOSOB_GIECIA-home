# aplikacja/baza_komentarzy — katalog bazy podpowiedzi

AKTYWNY katalog bazy podpowiedzi **Komentarz dla technologów / INFO /
KOOP-USŁUGA** (od 2026-08-19). Czytają go: aplikacja (`config.py`:
`KATALOG_BAZY_KOMENTARZY`), pipeline (`DOMYSLNA_BAZA_KOMENTARZY`), moduł
WGRAJ DO BAZY PODPOWIEDZI oraz `../../tworzenie_bazy/buduj_baze_komentarzy.py`.
Katalog nadpisuje zmienna środowiskowa `KATALOG_BAZY_KOMENTARZY`.

## Dlaczego OSOBNY katalog (ważne)

Baza podpowiedzi leżała początkowo razem z bazą gięcia. To było ryzykowne:
funkcja **„Scal bazę (MERGE + archiwum)"** przegląda katalog bazy gięcia
i scala z niego pliki, a resztę odkłada do `backupy/`. Plik
`baza_komentarzy*.xlsx` w tamtym katalogu mógł zostać wciągnięty do scalania
albo zarchiwizowany — czyli baza podpowiedzi zniknęłaby przy jednym kliknięciu.

Rozdzielenie katalogów usuwa ten problem u źródła, zamiast liczyć na to, że
scalanie filtruje nazwy poprawnie. Na QNAP odpowiada temu:

```
//192.168.13.6/baza/.data/sql_data/data/baza_giecia      <- baza sposobu gięcia
//192.168.13.6/baza/.data/sql_data/data/baza_komentarzy  <- TA baza
```

W Dockerze są to dwa niezależne wolumeny CIFS (`/mnt/baza_giecia`
i `/mnt/baza_komentarzy`).

## Konwencja (analogiczna do bazy gięcia)

- czytane są pliki `.xlsx`/`.xlsm` z WIERZCHU katalogu, których nazwa
  zaczyna się od `baza_komentarzy`,
- podfoldery są pomijane — backupy trzymamy w `backupy/`,
- klucz to sama **`Nazwa`** (`Zeinr_pPosn`) — BEZ `Material_Zlozenia`
  (komentarz to cecha elementu, nie jego miejsca w złożeniu),
- scalanie wielu plików idzie **per pole**: przy tym samym kluczu wygrywa
  wartość z najnowszego pliku, ale osobno dla KOMENTARZ / INFO / KOOP,
- moduł WGRAJ DO BAZY PODPOWIEDZI zapisuje tu pliki
  `baza_komentarzy_wgranie_<DDMMRRRR>.xlsx`.

## Zawartość

| plik | zawartość | kluczy |
|---|---|---|
| `baza_komentarzy.xlsx` | zbudowana ze 162 list roboczych (2025 + 2026) | 6332 |

Z tego: 4464 z komentarzem, 2783 z INFO, 3858 z KOOP/USŁUGA, 59 z flagą
„pozycja bywała usuwana".

Pełną przebudowę robi się poleceniem:

```bash
cd ../../tworzenie_bazy && python buduj_baze_komentarzy.py --katalog ../listy_robocze
```

Reguły filtrowania i kanonizacji (oraz **dlaczego** akurat takie) opisuje
`../../CLAUDE.md`, sekcja „Baza podpowiedzi — dlaczego tak".
