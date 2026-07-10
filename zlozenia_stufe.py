# -*- coding: utf-8 -*-
"""
Skrypt 2: wykrywanie ZŁOŻEŃ na podstawie kolumn Stufe / Zeinr / ZEF / ZEV.

Uruchomienie w folderze z plikami Excel:
    python zlozenia_stufe.py              <- pokaże listę plików do wyboru
    python zlozenia_stufe.py 3            <- weź plik nr 3 z listy
    python zlozenia_stufe.py "plik.xlsx"  <- weź plik po nazwie

Reguły (wiersz dostaje "ZŁOŻENIE" w kolumnie ZAKUPY, gdy spełnia
przynajmniej jedną):
 R1. pierwszy od góry wiersz z niepustym Zeinr  -> złożenie główne (top),
 R2. niepusta wartość w ZEF albo ZEV            -> złożenie,
 R3. pozycja ma "dzieci" wg hierarchii Stufe    -> złożenie
     (następny wiersz z niepustym Stufe ma GŁĘBSZY poziom, np. po ..2
      następuje ...3; łapie złożenia bez wartości w ZEF/ZEV).

Pozostałe zasady jak w skrypcie 1: pierwsza zakładka, nagłówek szukany
w pierwszych 30 wierszach, brakująca kolumna ZAKUPY dodawana na końcu,
wynik zapisywany jako KOPIA <nazwa>_ZLOZENIA_STUFE.<roz> (oryginał
nietknięty).
"""
import sys
from pathlib import Path

import openpyxl
from openpyxl.utils import get_column_letter

SUFIKS_WYNIKU = "_ZLOZENIA_STUFE"


def przygotuj_konsole():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def puste(wartosc):
    return wartosc is None or str(wartosc).strip() == ""


def wybierz_plik():
    folder = Path.cwd()
    pliki = sorted(
        p for p in folder.iterdir()
        if p.suffix.lower() in (".xlsx", ".xlsm")
        and not p.name.startswith("~$")
        and "_ZLOZENIA_" not in p.stem          # pomiń wyniki poprzednich uruchomień
    )
    if not pliki:
        print(f"Brak plików Excel (.xlsx/.xlsm) w folderze: {folder}")
        sys.exit(1)

    # opcjonalny argument: numer z listy albo nazwa pliku
    if len(sys.argv) > 1:
        arg = sys.argv[1].strip()
        if arg.isdigit() and 1 <= int(arg) <= len(pliki):
            return pliki[int(arg) - 1]
        kandydat = folder / arg
        if kandydat.is_file():
            return kandydat
        print(f"Nie znaleziono pliku: {arg}")
        sys.exit(1)

    print(f"Pliki Excel w folderze: {folder}\n")
    for i, p in enumerate(pliki, 1):
        print(f"  {i:2}. {p.name}")
    while True:
        wybor = input("\nWybierz numer pliku: ").strip()
        if wybor.isdigit() and 1 <= int(wybor) <= len(pliki):
            return pliki[int(wybor) - 1]
        print("Podaj numer z listy.")


def znajdz_naglowek(ws, wymagane, max_wierszy=30):
    """Zwraca (nr_wiersza_nagłówka, {nazwa_kolumny_lower: nr_kolumny})."""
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


def kolumna_zakupy(ws, wiersz_naglowka, kolumny):
    kol = kolumny.get("zakupy")
    if kol is None:
        kol = ws.max_column + 1
        ws.cell(wiersz_naglowka, kol).value = "ZAKUPY"
        print(f"Uwaga: brak kolumny ZAKUPY - dodano nową ({get_column_letter(kol)}).")
    return kol


def poziom_stufe(wartosc):
    """Poziom zagnieżdżenia ze Stufe: '.1' -> 1, '..2' -> 2, '...3' -> 3.
    Rozumie też czyste liczby (1, '2'). Puste/nieczytelne -> None."""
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


def main():
    przygotuj_konsole()
    plik = wybierz_plik()
    print(f"\nPlik: {plik.name}")

    wb = openpyxl.load_workbook(plik, keep_vba=(plik.suffix.lower() == ".xlsm"))
    ws = wb.worksheets[0]
    print(f"Zakładka: {ws.title}")

    wiersz_naglowka, kolumny = znajdz_naglowek(ws, ["zeinr"])
    if wiersz_naglowka is None:
        print("Nie znaleziono nagłówka z kolumną 'Zeinr' w pierwszych 30 wierszach.")
        sys.exit(1)
    kol_zeinr = kolumny["zeinr"]
    kol_stufe = kolumny.get("stufe")
    kol_zef = kolumny.get("zef")
    kol_zev = kolumny.get("zev")
    for nazwa, kol in (("Stufe", kol_stufe), ("ZEF", kol_zef), ("ZEV", kol_zev)):
        if kol is None:
            print(f"Uwaga: brak kolumny {nazwa} - reguła z jej udziałem będzie pominięta.")
    kol_zakupy = kolumna_zakupy(ws, wiersz_naglowka, kolumny)

    # wczytaj dane: (wiersz, poziom Stufe, Zeinr, ZEF, ZEV)
    dane = []
    for r in range(wiersz_naglowka + 1, ws.max_row + 1):
        dane.append((
            r,
            poziom_stufe(ws.cell(r, kol_stufe).value) if kol_stufe else None,
            ws.cell(r, kol_zeinr).value,
            ws.cell(r, kol_zef).value if kol_zef else None,
            ws.cell(r, kol_zev).value if kol_zev else None,
        ))

    # dla każdego wiersza: poziom następnego wiersza z niepustym Stufe
    nastepny_poziom = [None] * len(dane)
    ostatni = None
    for i in range(len(dane) - 1, -1, -1):
        nastepny_poziom[i] = ostatni
        if dane[i][1] is not None:
            ostatni = dane[i][1]

    # R1: pierwszy od góry wiersz z niepustym Zeinr
    pierwszy_wiersz_zeinr = next(
        (r for r, _, zeinr, _, _ in dane if not puste(zeinr)), None)

    ile = ile_r1 = ile_r2 = ile_r3 = 0
    for i, (r, poziom, zeinr, zef, zev) in enumerate(dane):
        powody = []
        if r == pierwszy_wiersz_zeinr:
            powody.append("R1 pierwszy Zeinr")
            ile_r1 += 1
        if not puste(zef) or not puste(zev):
            powody.append("R2 ZEF/ZEV")
            ile_r2 += 1
        if (poziom is not None and nastepny_poziom[i] is not None
                and nastepny_poziom[i] > poziom):
            powody.append("R3 dzieci wg Stufe")
            ile_r3 += 1
        if powody:
            ws.cell(r, kol_zakupy).value = "ZŁOŻENIE"
            ile += 1

    wynik = plik.with_name(plik.stem + SUFIKS_WYNIKU + plik.suffix)
    wb.save(wynik)
    print(f"\nZŁOŻENIE wpisano w {ile} wierszach, w tym spełniały:")
    print(f"  R1 pierwszy Zeinr od góry : {ile_r1}")
    print(f"  R2 wartość w ZEF/ZEV      : {ile_r2}")
    print(f"  R3 dzieci wg Stufe        : {ile_r3}")
    print("(reguły mogą się nakładać, dlatego suma > liczba wierszy)")
    print(f"Zapisano kopię: {wynik.name}")


if __name__ == "__main__":
    main()
