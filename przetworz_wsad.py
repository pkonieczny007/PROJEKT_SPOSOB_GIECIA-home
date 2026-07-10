# -*- coding: utf-8 -*-
"""Wsadowe przetwarzanie list roboczych pipeline'em SPOSÓB GIĘCIA.

Kolejność: podany rok, od najwyższego numeru zlecenia.
Wynik: kopia z propozycjami w folderze wyniki_v3/.
Błąd pojedynczego wykazu NIE przerywa całości — jest pomijany, lecimy dalej.
Na bieżąco (po każdym pliku) aktualizowany jest plik statusu:
    rok | nazwa wykazu | numer | status | uwagi
gdzie status "zrobione" jest zielony, a "NIEZROBIONE" czerwony.

Uruchomienie:
    python przetworz_wsad.py 2026
    python przetworz_wsad.py 2025
"""
import os
import re
import sys
import time
import traceback
from pathlib import Path

import openpyxl
from openpyxl.styles import Font, PatternFill

sys.path.insert(0, str(Path(__file__).parent / "aplikacja"))
from core.pipeline import przetworz_wykaz  # noqa: E402

KATALOG = Path(__file__).parent
FOLDER_LISTY = KATALOG / "listy_robocze"
FOLDER_WYNIKI = KATALOG / "wyniki_v3"
PLIK_STATUS = KATALOG / "wyniki_v3" / "STATUS_przetwarzania.xlsx"

CZERWONY = Font(color="FFC00000", bold=True)
ZIELONY = Font(color="FF107C10")
NAGLOWEK_FONT = Font(bold=True, color="FFFFFFFF")
NAGLOWEK_TLO = PatternFill("solid", fgColor="FF1F4E5F")


def rok_numer(nazwa):
    m = re.match(r"(\d{4})__(\d+)\.", nazwa)
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


def pliki_rocznika(rok):
    pliki = [f for f in os.listdir(FOLDER_LISTY)
             if f.lower().endswith((".xlsx", ".xlsm")) and not f.startswith("~$")]
    wybrane = [f for f in pliki if rok_numer(f)[0] == rok]
    return sorted(wybrane, key=lambda f: rok_numer(f)[1], reverse=True)


def wczytaj_status():
    """Zwraca (workbook, worksheet, {nazwa_wykazu: nr_wiersza}) — plik statusu
    tworzony jest raz i dopisywany, żeby nie gubić już zrobionych roczników."""
    if PLIK_STATUS.exists():
        wb = openpyxl.load_workbook(PLIK_STATUS)
        ws = wb["STATUS"]
        istniejace = {ws.cell(r, 2).value: r for r in range(2, ws.max_row + 1)
                      if ws.cell(r, 2).value}
        return wb, ws, istniejace
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "STATUS"
    for c, tytul in enumerate(["rok", "nazwa wykazu", "numer", "status", "uwagi"], 1):
        kom = ws.cell(1, c, tytul)
        kom.font = NAGLOWEK_FONT
        kom.fill = NAGLOWEK_TLO
    ws.column_dimensions["A"].width = 6
    ws.column_dimensions["B"].width = 70
    ws.column_dimensions["C"].width = 7
    ws.column_dimensions["D"].width = 13
    ws.column_dimensions["E"].width = 90
    ws.freeze_panes = "A2"
    return wb, ws, {}


def zapisz_wiersz(ws, wiersz, rok, nazwa, numer, zrobione, uwagi):
    ws.cell(wiersz, 1, rok)
    ws.cell(wiersz, 2, nazwa)
    ws.cell(wiersz, 3, numer)
    kom_status = ws.cell(wiersz, 4, "zrobione" if zrobione else "NIEZROBIONE")
    kom_status.font = ZIELONY if zrobione else CZERWONY
    kom_uwagi = ws.cell(wiersz, 5, uwagi)
    if not zrobione:
        kom_uwagi.font = CZERWONY


def main():
    if len(sys.argv) < 2 or not sys.argv[1].isdigit():
        print("Użycie: python przetworz_wsad.py <rok>   (np. 2026)")
        sys.exit(1)
    rok = int(sys.argv[1])
    FOLDER_WYNIKI.mkdir(exist_ok=True)

    pliki = pliki_rocznika(rok)
    if not pliki:
        print(f"Brak plików dla rocznika {rok}.")
        sys.exit(1)

    wb_status, ws_status, istniejace = wczytaj_status()
    print(f"=== Przetwarzanie {len(pliki)} wykazów rocznika {rok} "
          f"(od najwyższego numeru) ===\n")

    ok = blad = 0
    for i, nazwa in enumerate(pliki, 1):
        numer = rok_numer(nazwa)[1]
        we = FOLDER_LISTY / nazwa
        stem = Path(nazwa).stem
        wy = FOLDER_WYNIKI / f"{stem}_SPOSOB_GIECIA_v3{Path(nazwa).suffix}"
        print(f"[{i}/{len(pliki)}] nr {numer}: {nazwa[:65]}...", end=" ", flush=True)
        t0 = time.time()
        try:
            raport = przetworz_wykaz(we, wy)
            zrobione = True
            uwagi = (f"blachy={raport['blachy']}, propozycje={raport['propozycje_dopasowane']}, "
                     f"z_bazy={raport['z_bazy_sprawdzone']}, prop_PL={raport.get('z_propozycji_pl', 0)}, "
                     f"do_sprawdz={raport['do_sprawdzenia']}, brak_prop={raport['brak_propozycji']}, "
                     f"{raport['czas_s']}s")
            if raport.get("uwagi"):
                uwagi += " | " + "; ".join(raport["uwagi"])
            ok += 1
            print(f"OK ({time.time()-t0:.1f}s)")
        except Exception as e:
            zrobione = False
            uwagi = f"BŁĄD: {type(e).__name__}: {e}"
            blad += 1
            print(f"BŁĄD: {type(e).__name__}: {e}")
            traceback.print_exc(file=sys.stdout)
            if wy.exists():
                try:
                    wy.unlink()  # nie zostawiaj niepełnego wyniku
                except OSError:
                    pass

        wiersz = istniejace.get(nazwa, ws_status.max_row + 1)
        zapisz_wiersz(ws_status, wiersz, rok, nazwa, numer, zrobione, uwagi)
        # zapis po KAŻDYM pliku — status na bieżąco, odporny na przerwanie
        try:
            wb_status.save(PLIK_STATUS)
        except PermissionError:
            print("   ⚠ Nie mogę zapisać statusu (plik otwarty w Excelu?) — "
                  "zapiszę przy kolejnym.")

    print(f"\n=== Rocznik {rok} zakończony: {ok} zrobione, {blad} niezrobione ===")
    print(f"Wyniki: {FOLDER_WYNIKI}")
    print(f"Status: {PLIK_STATUS}")


if __name__ == "__main__":
    main()
