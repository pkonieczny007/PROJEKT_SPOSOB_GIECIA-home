# -*- coding: utf-8 -*-
"""Krok 2 mechaniki: Nazwa (Zeinr_pPosn), dopasowanie propozycji z elementy1.xlsx,
rozbicie propozycji po "_" od kolumny BX oraz propozycja technologii (6. część).

Dopasowanie 1:1 ze skryptem wzorcowym INTEGRA 3.0.0: wzorzec
re.escape(nazwa) + r"(?!\\d)" szukany w kolumnie 'Referencja' pliku
elementy1.xlsx, wynik z kolumny 'Referencja1' (pierwsze = najświeższe trafienie).
"""
import re
from pathlib import Path

import pandas as pd
from openpyxl.utils import column_index_from_string

from .wykaz import puste, tekst
from .zakupy import czy_blacha

KOLUMNA_ROZBICIA = column_index_from_string("BX")

_cache_elementy = {}


def wczytaj_elementy(sciezka):
    """Wczytuje elementy1.xlsx (Referencja -> Referencja1); cache po mtime pliku."""
    sciezka = Path(sciezka)
    klucz = (str(sciezka), sciezka.stat().st_mtime)
    if klucz not in _cache_elementy:
        _cache_elementy.clear()
        df = pd.read_excel(sciezka, dtype=str)
        for kol in ("Referencja", "Referencja1"):
            if kol not in df.columns:
                raise ValueError(f"Plik {sciezka.name} nie zawiera kolumny '{kol}'")
        _cache_elementy[klucz] = df[["Referencja", "Referencja1"]].fillna("")
    return _cache_elementy[klucz]


def dopasuj_propozycje(ws, wiersz_naglowka, kol_zakupy, kol_zeinr, kol_posn,
                       kol_nazwa, kol_propozycja, elementy_df):
    """Dla wierszy BLACHA: Nazwa = Zeinr_pPosn i propozycja z elementy1.xlsx."""
    ile_nazw = ile_dopasowan = 0
    pamiec = {}          # ta sama Nazwa nie jest szukana dwa razy
    referencje = elementy_df["Referencja"] if elementy_df is not None else None

    for r in range(wiersz_naglowka + 1, ws.max_row + 1):
        if not czy_blacha(ws.cell(r, kol_zakupy).value):
            continue
        zeinr = tekst(ws.cell(r, kol_zeinr).value)
        if not zeinr:
            continue
        posn = tekst(ws.cell(r, kol_posn).value) if kol_posn else ""
        nazwa = f"{zeinr}_p{posn}"
        ws.cell(r, kol_nazwa).value = nazwa
        ile_nazw += 1

        if referencje is None:
            continue
        if nazwa not in pamiec:
            wzor = re.escape(nazwa) + r"(?!\d)"
            trafienia = elementy_df[referencje.str.contains(wzor, na=False, regex=True)]
            pamiec[nazwa] = trafienia.iloc[0]["Referencja1"] if not trafienia.empty else ""
        if pamiec[nazwa]:
            ws.cell(r, kol_propozycja).value = pamiec[nazwa]
            ile_dopasowan += 1

    return {"nazwy": ile_nazw, "dopasowane": ile_dopasowan}


def _czesc_do_komorki(czesc):
    """Liczby całkowite jako int (jak w excelowym 'tekst na kolumny')."""
    return int(czesc) if czesc.isdigit() else czesc


def rozbij_propozycje(ws, wiersz_naglowka, kol_propozycja):
    """Rozbija propozycję po "_" do bloku kolumn od BX; gdy blok zajęty,
    przesuwa się w prawo do najbliższego wolnego (zasada z opisu)."""
    rozbite = {}
    max_czesci = 0
    for r in range(wiersz_naglowka + 1, ws.max_row + 1):
        prop = tekst(ws.cell(r, kol_propozycja).value)
        if not prop:
            continue
        czesci = prop.split("_")
        rozbite[r] = czesci
        max_czesci = max(max_czesci, len(czesci))
    if not rozbite:
        return {"kolumna_startowa": None, "wierszy": 0}

    def blok_wolny(start):
        if start > ws.max_column:
            return True
        for c in range(start, min(start + max_czesci - 1, ws.max_column) + 1):
            for r in range(wiersz_naglowka, ws.max_row + 1):
                if not puste(ws.cell(r, c).value):
                    return False
        return True

    start = KOLUMNA_ROZBICIA
    while not blok_wolny(start):
        start += 1

    ws.cell(wiersz_naglowka, start).value = "propozycja"
    for r, czesci in rozbite.items():
        for i, czesc in enumerate(czesci):
            if czesc != "":
                ws.cell(r, start + i).value = _czesc_do_komorki(czesc)
    return {"kolumna_startowa": start, "wierszy": len(rozbite)}


def technologia_z_propozycji(ws, wiersz_naglowka, kol_propozycja, kol_technologia):
    """Kolumna propozycja_technologii = 6. część propozycji (np. GS z
    10_S355_51730649_p5_2st_GS_M_80_). Gięcie mają technologie na G: G/GS/GSO."""
    ile = ile_g = 0
    for r in range(wiersz_naglowka + 1, ws.max_row + 1):
        prop = tekst(ws.cell(r, kol_propozycja).value)
        if not prop:
            continue
        czesci = prop.split("_")
        if len(czesci) >= 6 and czesci[5].strip():
            technologia = czesci[5].strip()
            ws.cell(r, kol_technologia).value = technologia
            ile += 1
            if technologia.upper().startswith("G"):
                ile_g += 1
    return {"technologie": ile, "giecie": ile_g}
