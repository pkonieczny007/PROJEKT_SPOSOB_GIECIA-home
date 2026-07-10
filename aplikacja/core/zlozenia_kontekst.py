# -*- coding: utf-8 -*-
"""Krok 3 mechaniki: Material_Zlozenia i Bezeichnung_Zlozenia.

Z wiersza złożenia (ZAKUPY = ZŁOŻENIE) pobierane są wartości Material
i Bezeichnung, a następnie wypełniane w dół dla wszystkich wierszy poniżej,
aż do następnego złożenia (odpowiednik ręcznego "wypełnij w dół" z testów).
"""
from .wykaz import tekst
from .zakupy import czy_zlozenie


def wypelnij_kontekst_zlozen(ws, wiersz_naglowka, kol_zakupy, kol_material,
                             kol_bezeichnung, kol_mz, kol_bz):
    biezacy_material = ""
    biezacy_opis = ""
    ile_zlozen = 0
    for r in range(wiersz_naglowka + 1, ws.max_row + 1):
        if czy_zlozenie(ws.cell(r, kol_zakupy).value):
            ile_zlozen += 1
            biezacy_material = tekst(ws.cell(r, kol_material).value) if kol_material else ""
            biezacy_opis = tekst(ws.cell(r, kol_bezeichnung).value) if kol_bezeichnung else ""
        if biezacy_material:
            ws.cell(r, kol_mz).value = biezacy_material
        if biezacy_opis:
            ws.cell(r, kol_bz).value = biezacy_opis
    return {"zlozenia": ile_zlozen}
