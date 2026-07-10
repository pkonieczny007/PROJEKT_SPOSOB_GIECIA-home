# -*- coding: utf-8 -*-
"""Zbiorcza budowa bazy sposobu gięcia z całego rocznika list roboczych.

Przetwarza wykazy z `listy_robocze/` dla wskazanego roku, od NAJWYŻSZEGO
numeru zlecenia w dół (najświeższe dane pierwsze — przy zdublowanym kluczu
pierwszy wpis wygrywa, czyli wygrywa nowsza lista). Problematyczny wykaz
jest POMIJANY (błąd trafia do rejestru), przetwarzanie idzie dalej.

Postęp zapisywany na bieżąco (po każdym pliku) do rejestru Excel:
rok | wykaz | status | wpisów | uwagi — status "niezrobione" czerwoną
czcionką. Rejestr jest dopisywany (kolejne uruchomienia/roczniki dokładają
wiersze), nazwa NIE zaczyna się od "baza_sposobu_giecia", więc aplikacja
go nie czyta.

Użycie:
    python buduj_baze_zbiorczo.py 2026 [--wynik baza_sposobu_giecia_v3.xlsx]
                                       [--rejestr przetwarzanie_wykazow.xlsx]
                                       [--listy ../listy_robocze]
"""
import argparse
import re
import sys
from pathlib import Path

import openpyxl
from openpyxl.styles import Font

from buduj_baze import (
    KATALOG_BAZY,
    SCHEMAT,
    naglowki_ze_schematu,
    scal_wpisy,
    wolna_nazwa,
    zapisz_baze,
    zbierz_wpisy,
)

KATALOG = Path(__file__).resolve().parent
KATALOG_PROJEKTU = KATALOG.parent
DOMYSLNE_LISTY = KATALOG_PROJEKTU / "listy_robocze"

CZERWONA = Font(color="FF0000")
POGRUBIONA = Font(bold=True)
NAGLOWKI_REJESTRU = ["rok", "wykaz", "status", "wpisów", "uwagi"]

# nazwa pliku listy: "2026__52. Bestellung ...", numer zlecenia po roku
_WZOR_NAZWY = re.compile(r"^(\d{4})__\s*(\d+)\s*\.")


def pliki_rocznika(katalog_list, rok):
    """Listy robocze danego roku, od najwyższego numeru zlecenia w dół."""
    katalog_list = Path(katalog_list)
    pliki = []
    for p in katalog_list.iterdir():
        if not p.is_file() or p.suffix.lower() not in (".xlsx", ".xlsm"):
            continue
        if p.name.startswith("~$"):
            continue
        m = _WZOR_NAZWY.match(p.name)
        if m and m.group(1) == str(rok):
            pliki.append((int(m.group(2)), p))
    return [p for _, p in sorted(pliki, key=lambda x: -x[0])]


def otworz_rejestr(sciezka_rejestru):
    """Otwiera (lub tworzy z nagłówkiem) rejestr przetwarzania."""
    sciezka_rejestru = Path(sciezka_rejestru)
    if sciezka_rejestru.exists():
        wb = openpyxl.load_workbook(sciezka_rejestru)
        return wb, wb.worksheets[0]
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "rejestr"
    for c, naglowek in enumerate(NAGLOWKI_REJESTRU, 1):
        ws.cell(1, c, naglowek).font = POGRUBIONA
    return wb, ws


def dopisz_do_rejestru(wb, ws, sciezka_rejestru, rok, nazwa, status, ile, uwagi):
    """Dopisuje wiersz i od razu zapisuje plik ("w międzyczasie")."""
    r = ws.max_row + 1
    ws.cell(r, 1).value = rok
    ws.cell(r, 2).value = nazwa
    komorka_statusu = ws.cell(r, 3)
    komorka_statusu.value = status
    if status == "niezrobione":
        komorka_statusu.font = CZERWONA
    ws.cell(r, 4).value = ile
    ws.cell(r, 5).value = "; ".join(uwagi)[:2000] if uwagi else ""
    wb.save(sciezka_rejestru)


def przetworz_rocznik(rok, katalog_list=DOMYSLNE_LISTY,
                      sciezka_wyniku=None, sciezka_rejestru=None):
    """Buduje bazę z całego rocznika + prowadzi rejestr. Zwraca raport."""
    pliki = pliki_rocznika(katalog_list, rok)
    if not pliki:
        raise ValueError(f"Brak list roboczych dla roku {rok} w {katalog_list}")

    sciezka_rejestru = Path(sciezka_rejestru) if sciezka_rejestru else \
        KATALOG / "przetwarzanie_wykazow.xlsx"
    wb_rej, ws_rej = otworz_rejestr(sciezka_rejestru)

    listy_wpisow = []
    zrodla = []
    uwagi_bazy = []
    zrobione = niezrobione = 0
    for plik in pliki:
        print(f"  {plik.name} ... ", end="", flush=True)
        try:
            wpisy, uwagi = zbierz_wpisy(plik)
        except Exception as wyjatek:  # noqa: BLE001 - wykaz pomijamy, jedziemy dalej
            niezrobione += 1
            print(f"NIEZROBIONE ({wyjatek})")
            dopisz_do_rejestru(wb_rej, ws_rej, sciezka_rejestru, rok,
                               plik.name, "niezrobione", "", [str(wyjatek)])
            continue
        zrobione += 1
        if not wpisy:
            uwagi.append("0 wpisów — brak wierszy BLACHA z wypełnionym "
                         "'sposób gięcia'.")
        listy_wpisow.append(wpisy)
        zrodla.append((plik.name, len(wpisy)))
        uwagi_bazy.extend(uwagi)
        print(f"zrobione ({len(wpisy)} wpisów)")
        dopisz_do_rejestru(wb_rej, ws_rej, sciezka_rejestru, rok,
                           plik.name, "zrobione", len(wpisy), uwagi)

    wpisy, duplikaty, konflikty = scal_wpisy(listy_wpisow)
    if duplikaty:
        uwagi_bazy.append(f"Scalono {duplikaty} zdublowanych kluczy "
                          "(Nazwa, Material_Zlozenia) — pierwszy wpis wygrywa "
                          "(listy szły od najwyższego numeru, czyli wygrywa "
                          "nowsza lista).")
    uwagi_bazy.extend(konflikty)

    sciezka_wyniku = Path(sciezka_wyniku) if sciezka_wyniku else \
        KATALOG_BAZY / "baza_sposobu_giecia_v3.xlsx"
    zapisano = zapisz_baze(wpisy, naglowki_ze_schematu(SCHEMAT),
                           sciezka_wyniku, zrodla, uwagi_bazy)

    return {
        "rok": rok,
        "plikow": len(pliki),
        "zrobione": zrobione,
        "niezrobione": niezrobione,
        "wpisow": len(wpisy),
        "duplikaty": duplikaty,
        "konflikty": len(konflikty),
        "plik": str(zapisano),
        "rejestr": str(sciezka_rejestru),
    }


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(
        description="Zbiorcza budowa bazy sposobu gięcia z rocznika list.")
    parser.add_argument("rok", help="rok list roboczych, np. 2026")
    parser.add_argument("--wynik", default=None,
                        help="plik wynikowy bazy (domyślnie "
                             "baza_sposobu_giecia_v3.xlsx w aplikacja/baza)")
    parser.add_argument("--rejestr", default=None,
                        help="rejestr przetwarzania (domyślnie "
                             "przetwarzanie_wykazow.xlsx obok skryptu)")
    parser.add_argument("--listy", default=str(DOMYSLNE_LISTY),
                        help="katalog list roboczych")
    args = parser.parse_args()

    print(f"Rocznik {args.rok}, listy z: {args.listy}")
    raport = przetworz_rocznik(args.rok, args.listy, args.wynik, args.rejestr)
    print(f"\nPlików: {raport['plikow']}, zrobione: {raport['zrobione']}, "
          f"niezrobione: {raport['niezrobione']}")
    print(f"Wpisów w bazie (po scaleniu): {raport['wpisow']} "
          f"(duplikaty: {raport['duplikaty']}, konflikty: {raport['konflikty']})")
    print(f"Baza:    {raport['plik']}")
    print(f"Rejestr: {raport['rejestr']}")
