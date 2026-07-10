# -*- coding: utf-8 -*-
"""Krok 4 mechaniki: wykrywanie prawych/lewych.

a) Samodzielna część "P" lub "L" w propozycji (np. ..._GS_7473_P albo ..._P_1)
   oznacza wersję prawą/lewą. Uwaga: małe "p" w części pozycji (p2, p5) NIE
   jest trafieniem, dlatego części porównujemy dokładnie (case-sensitive).

b) RYSUNEK WIELOPOZYCYJNY: gdy ten sam Zeinr ma w wykazie kilka różnych
   pozycji (p3, p4, ...), to pozycja określa stronę (np. p3 = jak pokazano,
   p4 = lustro). Propozycja jest dopasowana po dokładnej nazwie Zeinr_pPosn,
   więc jej końcówka P/L jest wtedy WIARYGODNA i wyznacza kierunek.
   (W przypadku ogólnym propozycja nie wskazuje kierunku, bo dobierana jest
   najświeższa — wtedy P/L oznacza tylko "sprawdź rysunek".)

c) Kierunek wg złożenia: Zeinr blachy == Material najbliższego złożenia
   wyżej -> "jak pokazano"; różne -> "lustro".
"""
from .wykaz import tekst
from .zakupy import czy_blacha


def czesc_p_l(propozycja):
    """Zwraca 'P'/'L', gdy propozycja zawiera samodzielną część P albo L."""
    for czesc in tekst(propozycja).split("_"):
        if czesc in ("P", "L"):
            return czesc
    return ""


def wypelnij_prawe_lewe(ws, wiersz_naglowka, kol_zakupy, kol_zeinr, kol_posn,
                        kol_propozycja, kol_mz, kol_pl, kol_kierunek):
    # najpierw zbierz dane blach i policz pozycje na rysunek (Zeinr)
    wiersze = []
    pozycje_zeinr = {}
    for r in range(wiersz_naglowka + 1, ws.max_row + 1):
        if not czy_blacha(ws.cell(r, kol_zakupy).value):
            continue
        zeinr = tekst(ws.cell(r, kol_zeinr).value)
        posn = tekst(ws.cell(r, kol_posn).value) if kol_posn else ""
        pl = czesc_p_l(ws.cell(r, kol_propozycja).value)
        material_zlozenia = tekst(ws.cell(r, kol_mz).value)
        wiersze.append((r, zeinr, posn, pl, material_zlozenia))
        if zeinr and posn:
            pozycje_zeinr.setdefault(zeinr, set()).add(posn)

    ile_pl = ile_lustro = ile_pokazano = 0
    wielopozycyjne = {}          # {wiersz: 'P'/'L'} — kierunek pewny z propozycji
    for r, zeinr, posn, pl, material_zlozenia in wiersze:
        if pl:
            ws.cell(r, kol_pl).value = pl
            ile_pl += 1
        kierunek = ""
        if pl and len(pozycje_zeinr.get(zeinr, ())) >= 2:
            # rysunek wielopozycyjny — pozycja określa stronę
            kierunek = "lustro" if pl == "L" else "jak pokazano"
            wielopozycyjne[r] = pl
        elif zeinr and material_zlozenia:
            kierunek = "jak pokazano" if zeinr == material_zlozenia else "lustro"
        if kierunek:
            ws.cell(r, kol_kierunek).value = kierunek
            if kierunek == "lustro":
                ile_lustro += 1
            else:
                ile_pokazano += 1

    return {"pl_z_propozycji": ile_pl, "jak_pokazano": ile_pokazano,
            "lustro": ile_lustro, "wielopozycyjne": wielopozycyjne}
