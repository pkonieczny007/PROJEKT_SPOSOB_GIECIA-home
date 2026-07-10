# -*- coding: utf-8 -*-
"""
Skrypt 1: wykrywanie ZŁOŻEŃ po POGRUBIENIU w kolumnie Zeinr.

Uruchomienie w folderze z plikami Excel:
    python zlozenia_pogrubienie.py              <- pokaże listę plików do wyboru
    python zlozenia_pogrubienie.py 3            <- weź plik nr 3 z listy
    python zlozenia_pogrubienie.py "plik.xlsx"  <- weź plik po nazwie

Działanie:
 - przetwarza PIERWSZĄ zakładkę pliku,
 - szuka wiersza nagłówka z kolumną "Zeinr" (w pierwszych 30 wierszach),
 - jeżeli komórka w kolumnie Zeinr jest NIEPUSTA i POGRUBIONA,
   wpisuje "ZŁOŻENIE" w kolumnie ZAKUPY tego wiersza,
 - gdy kolumny ZAKUPY nie ma, dodaje ją na końcu tabeli,
 - wynik zapisuje jako KOPIĘ <nazwa>_ZLOZENIA_POGRUBIENIE.<roz>,
   oryginał zostaje nietknięty.
"""
import sys
from pathlib import Path

import openpyxl
from openpyxl.utils import get_column_letter

SUFIKS_WYNIKU = "_ZLOZENIA_POGRUBIENIE"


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
    kol_zakupy = kolumna_zakupy(ws, wiersz_naglowka, kolumny)

    ile = 0
    for r in range(wiersz_naglowka + 1, ws.max_row + 1):
        komorka = ws.cell(r, kol_zeinr)
        if puste(komorka.value):
            continue
        if komorka.font is not None and komorka.font.bold:
            ws.cell(r, kol_zakupy).value = "ZŁOŻENIE"
            ile += 1

    wynik = plik.with_name(plik.stem + SUFIKS_WYNIKU + plik.suffix)
    wb.save(wynik)
    print(f"\nZŁOŻENIE wpisano w {ile} wierszach (pogrubiony Zeinr).")
    print(f"Zapisano kopię: {wynik.name}")


if __name__ == "__main__":
    main()
