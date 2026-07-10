# -*- coding: utf-8 -*-
"""Etap 3: budowa bazy sposobu gięcia z przerobionych list roboczych.

Z każdej listy (pierwsza karta) zbierane są wiersze BLACHA z wypełnioną
kolumną "sposób gięcia" (ręczna praca technologa). Wynik ma układ kolumn
zgodny ze schematem baza_sposobu_giecia.xlsx:

    wykaz | Zeinr | Posn | Nazwa | Material_Zlozenia | Bezeichnung_Zlozenia
          | sposób gięcia | baza_sposobu_giecia

Klucz bazy (jak w aplikacja/core/baza.py): (Nazwa, Material_Zlozenia),
Nazwa = Zeinr_pPosn, kod P/L/PL znormalizowany przez normalizuj_kierunek.

Pliki źródłowe NIE są modyfikowane (odczyt data_only, zapis tylko nowego
pliku bazy). Przy kolizji nazwy wyniku dodawany jest przyrostek _2, _3...

Użycie:
    python buduj_baze.py "lista1.xlsx" ["lista2.xlsm" ...] [--wynik plik.xlsx]
"""
import argparse
import sys
from pathlib import Path

import openpyxl
from openpyxl.styles import Font

KATALOG = Path(__file__).resolve().parent
KATALOG_PROJEKTU = KATALOG.parent
sys.path.insert(0, str(KATALOG_PROJEKTU / "aplikacja"))

from core.baza import normalizuj_kierunek                     # noqa: E402
from core.wykaz import tekst, znajdz_kolumne_prefix, znajdz_naglowek  # noqa: E402
from core.zakupy import czy_blacha, czy_zlozenie, uzupelnij_zakupy    # noqa: E402

# Pliki bazy mieszkają w aplikacja/baza (tu tylko narzędzia budowy).
KATALOG_BAZY = KATALOG_PROJEKTU / "aplikacja" / "baza"
SCHEMAT = KATALOG_BAZY / "baza_sposobu_giecia.xlsx"
NAGLOWKI = ["wykaz", "Zeinr", "Posn", "Nazwa", "Material_Zlozenia",
            "Bezeichnung_Zlozenia", "sposób gięcia", "baza_sposobu_giecia"]


def naglowki_ze_schematu(sciezka_schematu):
    """Układ kolumn z pierwszego wiersza schematu; gdy pliku brak — NAGLOWKI."""
    sciezka_schematu = Path(sciezka_schematu)
    if not sciezka_schematu.exists():
        return list(NAGLOWKI)
    wb = openpyxl.load_workbook(sciezka_schematu, read_only=True)
    ws = wb.worksheets[0]
    wiersz = next(ws.iter_rows(min_row=1, max_row=1, values_only=True), ())
    wb.close()
    kolumny = [tekst(v) for v in wiersz if tekst(v)]
    return kolumny or list(NAGLOWKI)


def zbierz_wpisy(sciezka_wykazu):
    """Wpisy do bazy z jednej listy roboczej (pierwsza karta).

    Zwraca (wpisy, uwagi); wpis to dict z kluczami jak NAGLOWKI.
    Wykaz otwierany jest data_only (wartości z cache zamiast formuł)
    i wyłącznie do odczytu — plik źródłowy pozostaje nietknięty.
    """
    sciezka_wykazu = Path(sciezka_wykazu)
    uwagi = []
    wb = openpyxl.load_workbook(sciezka_wykazu, data_only=True)
    ws = wb.worksheets[0]

    wiersz_nag, kolumny = znajdz_naglowek(ws, ["zeinr"])
    if wiersz_nag is None:
        wb.close()
        raise ValueError(f"{sciezka_wykazu.name}: brak nagłówka z kolumną 'Zeinr' "
                         "w pierwszych 30 wierszach pierwszej karty.")

    kol_zeinr = kolumny["zeinr"]
    kol_posn = kolumny.get("posn")
    kol_material = kolumny.get("material")
    kol_bezeichnung = znajdz_kolumne_prefix(ws, wiersz_nag, "bezeichnung")
    kol_sposob = kolumny.get("sposób gięcia") or kolumny.get("sposob giecia")
    if kol_sposob is None:
        wb.close()
        raise ValueError(f"{sciezka_wykazu.name}: brak kolumny 'sposób gięcia' — "
                         "lista nie wygląda na przerobioną.")
    if kol_posn is None:
        uwagi.append(f"{sciezka_wykazu.name}: brak kolumny Posn — Nazwa bez "
                     "numeru pozycji.")
    if kol_material is None:
        uwagi.append(f"{sciezka_wykazu.name}: brak kolumny Material — "
                     "Material_Zlozenia pozostanie puste.")

    # ZŁOŻENIE/BLACHA wg reguł aplikacji — tylko w PUSTE komórki ZAKUPY,
    # wyłącznie w pamięci (skoroszyt nie jest zapisywany)
    st = uzupelnij_zakupy(ws, wiersz_nag, kolumny)
    kol_zakupy = st["kolumna_zakupy"]
    uwagi.extend(f"{sciezka_wykazu.name}: {u}" for u in st.get("uwagi", []))

    wpisy = []
    material_zlozenia = opis_zlozenia = ""
    bez_kierunku = formuly = 0
    for r in range(wiersz_nag + 1, ws.max_row + 1):
        if czy_zlozenie(ws.cell(r, kol_zakupy).value):
            material_zlozenia = tekst(ws.cell(r, kol_material).value) if kol_material else ""
            opis_zlozenia = tekst(ws.cell(r, kol_bezeichnung).value) if kol_bezeichnung else ""
        if not czy_blacha(ws.cell(r, kol_zakupy).value):
            continue
        sposob = tekst(ws.cell(r, kol_sposob).value)
        if not sposob:
            continue
        zeinr = tekst(ws.cell(r, kol_zeinr).value)
        if not zeinr or zeinr.startswith("="):
            formuly += 1
            continue
        posn = tekst(ws.cell(r, kol_posn).value) if kol_posn else ""
        kod = normalizuj_kierunek(sposob)
        if not kod:
            bez_kierunku += 1
        wpisy.append({
            "wykaz": sciezka_wykazu.stem,
            "Zeinr": zeinr,
            "Posn": posn,
            "Nazwa": f"{zeinr}_p{posn}",
            "Material_Zlozenia": material_zlozenia,
            "Bezeichnung_Zlozenia": opis_zlozenia,
            "sposób gięcia": sposob,
            "baza_sposobu_giecia": kod,
        })
    wb.close()

    if formuly:
        uwagi.append(f"{sciezka_wykazu.name}: pominięto {formuly} wierszy ze "
                     "sposobem gięcia, ale bez czytelnego Zeinr (formuła bez "
                     "wartości / pusta komórka).")
    if bez_kierunku:
        uwagi.append(f"{sciezka_wykazu.name}: {bez_kierunku} wpisów bez "
                     "rozpoznanego kodu P/L/PL — kolumna baza_sposobu_giecia "
                     "pusta, do ręcznego uzupełnienia.")
    return wpisy, uwagi


def scal_wpisy(listy_wpisow):
    """Scala wpisy po kluczu (Nazwa, Material_Zlozenia) — pierwszy wygrywa
    (ta sama zasada co wczytaj_baze). Zwraca (scalone, duplikaty, konflikty)."""
    scalone = {}
    duplikaty = 0
    konflikty = []
    for wpisy in listy_wpisow:
        for wpis in wpisy:
            klucz = (wpis["Nazwa"], wpis["Material_Zlozenia"])
            if klucz not in scalone:
                scalone[klucz] = wpis
                continue
            duplikaty += 1
            if scalone[klucz]["baza_sposobu_giecia"] != wpis["baza_sposobu_giecia"]:
                konflikty.append(
                    f"KONFLIKT {klucz[0]} / {klucz[1]}: zostaje "
                    f"'{scalone[klucz]['baza_sposobu_giecia']}' "
                    f"(z {scalone[klucz]['wykaz']}), odrzucono "
                    f"'{wpis['baza_sposobu_giecia']}' (z {wpis['wykaz']}).")
    return list(scalone.values()), duplikaty, konflikty


def wolna_nazwa(sciezka):
    """Pierwsza nieistniejąca ścieżka: plik.xlsx, plik_2.xlsx, plik_3.xlsx..."""
    sciezka = Path(sciezka)
    if not sciezka.exists():
        return sciezka
    for i in range(2, 1000):
        kandydat = sciezka.with_name(f"{sciezka.stem}_{i}{sciezka.suffix}")
        if not kandydat.exists():
            return kandydat
    raise RuntimeError(f"Brak wolnej nazwy dla {sciezka}")


def zapisz_baze(wpisy, naglowki, sciezka_wyniku, zrodla, uwagi):
    """Nowy plik bazy: arkusz danych + arkusz 'raport' (źródła, uwagi)."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Arkusz1"
    pogrubienie = Font(bold=True)
    for c, naglowek in enumerate(naglowki, 1):
        komorka = ws.cell(1, c, naglowek)
        komorka.font = pogrubienie
    for r, wpis in enumerate(wpisy, 2):
        for c, naglowek in enumerate(naglowki, 1):
            ws.cell(r, c).value = wpis.get(naglowek, "")

    raport = wb.create_sheet("raport")
    raport.cell(1, 1, "Źródła (pierwsza karta każdego pliku)").font = pogrubienie
    w = 2
    for zrodlo, ile in zrodla:
        raport.cell(w, 1).value = zrodlo
        raport.cell(w, 2).value = ile
        w += 1
    w += 1
    raport.cell(w, 1, "Uwagi").font = pogrubienie
    w += 1
    if uwagi:
        for uwaga in uwagi:
            raport.cell(w, 1).value = uwaga
            w += 1
    else:
        raport.cell(w, 1).value = "(brak)"

    sciezka_wyniku = wolna_nazwa(sciezka_wyniku)
    wb.save(sciezka_wyniku)
    return sciezka_wyniku


def buduj_baze(pliki_wykazow, sciezka_wyniku=None, sciezka_schematu=SCHEMAT):
    """Pełna budowa bazy z listy plików. Zwraca raport (dict)."""
    naglowki = naglowki_ze_schematu(sciezka_schematu)
    listy_wpisow = []
    zrodla = []
    uwagi = []
    for plik in pliki_wykazow:
        wpisy, uwagi_pliku = zbierz_wpisy(plik)
        listy_wpisow.append(wpisy)
        zrodla.append((Path(plik).name, len(wpisy)))
        uwagi.extend(uwagi_pliku)

    wpisy, duplikaty, konflikty = scal_wpisy(listy_wpisow)
    if duplikaty:
        uwagi.append(f"Scalono {duplikaty} zdublowanych kluczy "
                     "(Nazwa, Material_Zlozenia) — pierwszy wpis wygrywa.")
    uwagi.extend(konflikty)

    sciezka_wyniku = Path(sciezka_wyniku) if sciezka_wyniku else \
        KATALOG_BAZY / "baza_sposobu_giecia_v2.xlsx"
    zapisano = zapisz_baze(wpisy, naglowki, sciezka_wyniku, zrodla, uwagi)

    return {
        "zrodla": zrodla,
        "wpisow": len(wpisy),
        "duplikaty": duplikaty,
        "konflikty": len(konflikty),
        "uwagi": uwagi,
        "plik": str(zapisano),
    }


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(
        description="Budowa bazy sposobu gięcia z przerobionych list roboczych.")
    parser.add_argument("pliki", nargs="+", help="listy robocze (.xlsx/.xlsm)")
    parser.add_argument("--wynik", default=None,
                        help="ścieżka pliku wynikowego (domyślnie "
                             "baza_sposobu_giecia_v2.xlsx w aplikacja/baza)")
    args = parser.parse_args()

    raport = buduj_baze(args.pliki, args.wynik)
    print("Źródła:")
    for zrodlo, ile in raport["zrodla"]:
        print(f"  {zrodlo}: {ile} wpisów")
    print(f"Wpisów w bazie (po scaleniu): {raport['wpisow']}")
    if raport["duplikaty"]:
        print(f"Zdublowane klucze: {raport['duplikaty']} "
              f"(w tym konflikty kodu: {raport['konflikty']})")
    for uwaga in raport["uwagi"]:
        print(f"UWAGA: {uwaga}")
    print(f"Zapisano: {raport['plik']}")
