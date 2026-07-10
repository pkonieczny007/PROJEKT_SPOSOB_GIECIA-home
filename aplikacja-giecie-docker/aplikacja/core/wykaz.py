# -*- coding: utf-8 -*-
"""
Funkcje pomocnicze operujące na arkuszu openpyxl (warstwa biblioteki).

Moduł jest CZYSTĄ biblioteką: nie ma tu print/input ani dostępu do konsoli.
Reguły odczytu Stufe oraz wyszukiwania nagłówka są przeniesione 1:1
ze skryptu wzorcowego `zlozenia_stufe_blacha.py`.
"""

from openpyxl.utils import get_column_letter


def puste(wartosc) -> bool:
    """True, gdy wartość jest None albo pustym/białym ciągiem znaków."""
    return wartosc is None or str(wartosc).strip() == ""


def tekst(wartosc) -> str:
    """Zamiana wartości komórki na tekst.

    - None                -> ""
    - float bez części ułamkowej (np. 5.0) -> "5" (bez ".0")
    - pozostałe           -> str(wartosc).strip()
    """
    if wartosc is None:
        return ""
    if isinstance(wartosc, float) and wartosc.is_integer():
        return str(int(wartosc))
    return str(wartosc).strip()


def poziom_stufe(wartosc):
    """Poziom zagnieżdżenia ze Stufe: '.1' -> 1, '..2' -> 2, '...3' -> 3.

    Rozumie też czyste liczby (1, '2'). Puste/nieczytelne -> None.
    (Logika identyczna jak w zlozenia_stufe_blacha.py.)
    """
    if wartosc is None:
        return None
    if isinstance(wartosc, (int, float)):
        return int(wartosc)
    s = str(wartosc).strip()
    if not s:
        return None
    reszta = s.lstrip(".")
    if reszta.isdigit():
        return int(reszta)
    kropki = len(s) - len(reszta)
    return kropki if kropki else None


def znajdz_naglowek(ws, wymagane, max_wierszy=30):
    """Zwraca (nr_wiersza_nagłówka, {nazwa_kolumny_lower: nr_kolumny}).

    Szuka w pierwszych `max_wierszy` wierszach pierwszego wiersza, który
    zawiera wszystkie `wymagane` nagłówki (porównanie bez wielkości liter).
    Przy powtórzonych nagłówkach zostaje PIERWSZA kolumna (setdefault).
    Gdy nie znaleziono -> (None, None).
    """
    wym = [w.lower() for w in wymagane]
    for r in range(1, min(ws.max_row, max_wierszy) + 1):
        kolumny = {}
        for c in range(1, ws.max_column + 1):
            v = ws.cell(r, c).value
            if isinstance(v, str) and v.strip():
                kolumny.setdefault(v.strip().lower(), c)
        if all(w in kolumny for w in wym):
            return r, kolumny
    return None, None


def naglowki(ws, wiersz) -> list:
    """Lista (nr_kolumny, tekst_naglowka) dla niepustych stringów w wierszu."""
    wynik = []
    for c in range(1, ws.max_column + 1):
        v = ws.cell(wiersz, c).value
        if isinstance(v, str) and v.strip():
            wynik.append((c, v.strip()))
    return wynik


def zapewnij_kolumne(ws, wiersz_naglowka, nazwa, aliasy=None, exact_case=False) -> int:
    """Zwraca numer kolumny o nagłówku `nazwa` (lub jednym z `aliasy`).

    Porównanie nagłówka po strip():
      - exact_case=False (domyślnie) -> bez rozróżniania wielkości liter,
      - exact_case=True              -> dokładnie.
    Gdy kolumny brak, dodaje nagłówek `nazwa` w kolumnie ws.max_column+1
    i zwraca jej indeks.
    """
    szukane = [nazwa] + list(aliasy or [])
    if not exact_case:
        szukane_cmp = [s.lower() for s in szukane]

    for c in range(1, ws.max_column + 1):
        v = ws.cell(wiersz_naglowka, c).value
        if not isinstance(v, str):
            continue
        naglowek = v.strip()
        if exact_case:
            if naglowek in szukane:
                return c
        else:
            if naglowek.lower() in szukane_cmp:
                return c

    kol = ws.max_column + 1
    ws.cell(wiersz_naglowka, kol).value = nazwa
    return kol


def znajdz_kolumne_prefix(ws, wiersz_naglowka, prefix):
    """Pierwsza (najniższy indeks) kolumna, której nagłówek (strip) zaczyna
    się od `prefix` (bez rozróżniania wielkości liter). Np. 'bezeichnung'
    łapie 'Bezeichnung.....................'. Gdy brak -> None.
    """
    prefix_low = prefix.strip().lower()
    for c in range(1, ws.max_column + 1):
        v = ws.cell(wiersz_naglowka, c).value
        if isinstance(v, str) and v.strip().lower().startswith(prefix_low):
            return c
    return None
