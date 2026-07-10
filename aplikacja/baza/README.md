# aplikacja/baza — katalog bazy danych aplikacji

AKTYWNY katalog bazy sposobu gięcia (od 2026-07-10). Domyślnie czytają go:
aplikacja (config.py: `KATALOG_BAZY`), pipeline (`DOMYSLNA_BAZA`), moduł
WGRAJ DO BAZY oraz narzędzia CLI z `../../tworzenie_bazy/`. Katalog można
nadpisać zmienną środowiskową `KATALOG_BAZY`.

## Konwencja

- czytane są pliki `.xlsx`/`.xlsm` z WIERZCHU katalogu, których nazwa
  zaczyna się od `baza_sposobu_giecia`,
- podfoldery są pomijane — backupy do `backupy/` z przedrostkiem `backup_`
  w nazwie (podwójne zabezpieczenie, na pewno nie zostaną odczytane),
- przy zdublowanym kluczu (Nazwa, Material_Zlozenia) wygrywa wpis
  z najnowszego pliku (mtime),
- moduł WGRAJ DO BAZY zapisuje tu pliki
  `baza_sposobu_giecia_wgranie_<DDMMRRRR>.xlsx`.

## Zawartość (2026-07-10)

| plik | zawartość | kluczy |
|---|---|---|
| `baza_sposobu_giecia.xlsx` | SCHEMAT kolumn + pierwotna baza (45677205) | 10 |
| `baza_sposobu_giecia_v3.xlsx` | rocznik 2026 (45 list) | 691 |
| `baza_sposobu_giecia_2025.xlsx` | rocznik 2025 (60 list) | 588 |
| `backupy/backup_baza_sposobu_giecia_v2.xlsx` | stara v2 (listy 51+52, zawarta w v3) | — |

Scalona baza: **1056 kluczy** (P=436, L=438, PL=182), wszystkie z kodem.
Rejestr przetwarzania roczników: `../../tworzenie_bazy/przetwarzanie_wykazow.xlsx`.
