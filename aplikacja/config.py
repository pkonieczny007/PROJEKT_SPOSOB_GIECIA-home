# -*- coding: utf-8 -*-
"""
Konfiguracja aplikacji SPOSÓB GIĘCIA.

Wszystkie stałe można nadpisać zmienną środowiskową (os.environ) o tej samej nazwie.
Ścieżki traktowane są jako obiekty pathlib.Path.
"""

import os
from pathlib import Path


def _srodowisko_sciezka(nazwa: str, domyslna: Path) -> Path:
    """Zwraca ścieżkę z os.environ (jeśli ustawiona) lub wartość domyślną."""
    wartosc = os.environ.get(nazwa)
    return Path(wartosc) if wartosc else domyslna


def _srodowisko_int(nazwa: str, domyslna: int) -> int:
    """Zwraca liczbę całkowitą ze zmiennej środowiskowej lub wartość domyślną."""
    wartosc = os.environ.get(nazwa)
    return int(wartosc) if wartosc else domyslna


def _srodowisko_bool(nazwa: str, domyslna: bool) -> bool:
    """Zwraca wartość logiczną ze zmiennej środowiskowej lub wartość domyślną."""
    wartosc = os.environ.get(nazwa)
    if wartosc is None:
        return domyslna
    return wartosc.strip().lower() in {"1", "true", "tak", "yes", "on"}


# Katalog główny aplikacji (folder, w którym leży ten plik).
KATALOG_APLIKACJI = Path(__file__).parent

# Foldery robocze na przesłane pliki i wyniki analizy.
FOLDER_UPLOAD = _srodowisko_sciezka("FOLDER_UPLOAD", KATALOG_APLIKACJI / "uploads")
FOLDER_WYNIKI = _srodowisko_sciezka("FOLDER_WYNIKI", KATALOG_APLIKACJI / "wyniki")

# Dozwolone rozszerzenia plików wejściowych (wykazy Excel).
DOZWOLONE_ROZSZERZENIA = {".xlsx", ".xlsm"}

# Maksymalny rozmiar przesyłanego pliku: 200 MB.
MAX_CONTENT_LENGTH = _srodowisko_int("MAX_CONTENT_LENGTH", 200 * 1024 * 1024)

# Ustawienia serwera.
PORT = _srodowisko_int("PORT", 5210)
HOST = os.environ.get("HOST", "0.0.0.0")
DEBUG = _srodowisko_bool("DEBUG", True)

# Katalog bazy sposobu gięcia oraz ścieżka bazy elementów (elementy1.xlsx).
# Baza to KATALOG: aplikacja czyta wszystkie pliki baza_sposobu_giecia*.xlsx
# z jego wierzchu (podfoldery, np. backupy/, są pomijane); tam też moduł
# WGRAJ DO BAZY zapisuje pliki baza_sposobu_giecia_wgranie_<data>.xlsx.
# Uwaga: pipeline zna własne domyślne ścieżki — poniższe służą do
# wyświetlenia informacji na stronie głównej i do modułu wgrywania.
KATALOG_BAZY = _srodowisko_sciezka(
    "KATALOG_BAZY",
    KATALOG_APLIKACJI / "baza",
)
FOLDER_BACKUPY = KATALOG_BAZY / "backupy"

# Baza podpowiedzi (komentarze / INFO / KOOP) ma WŁASNY katalog — celowo
# rozdzielony od bazy sposobu gięcia. Trzymanie obu w jednym katalogu było
# ryzykowne: funkcja „Scal bazę" przegląda katalog bazy gięcia i mogłaby
# wciągnąć plik baza_komentarzy*.xlsx do scalania albo odłożyć go do backupy/.
# Układ jest analogiczny do bazy gięcia: pliki baza_komentarzy*.xlsx na wierzchu,
# podfolder backupy/ pomijany przy czytaniu.
KATALOG_BAZY_KOMENTARZY = _srodowisko_sciezka(
    "KATALOG_BAZY_KOMENTARZY",
    KATALOG_APLIKACJI / "baza_komentarzy",
)
FOLDER_BACKUPY_KOMENTARZY = KATALOG_BAZY_KOMENTARZY / "backupy"
SCIEZKA_ELEMENTY = _srodowisko_sciezka(
    "SCIEZKA_ELEMENTY",
    KATALOG_APLIKACJI / "dane" / "elementy1.xlsx",
)
