# -*- coding: utf-8 -*-
"""
Wykrywanie ZŁOŻEŃ (Stufe / Zeinr / ZEF / ZEV) oraz BLACH (Bezeichnung).

Reguły przeniesione 1:1 ze skryptu wzorcowego `zlozenia_stufe_blacha.py`.
Warstwa biblioteki: bez print/input — funkcje zwracają wyniki jako dane.
"""

from core.wykaz import (
    puste,
    tekst,
    poziom_stufe,
    zapewnij_kolumne,
    znajdz_kolumne_prefix,
)

# Mapa polskich znaków diakrytycznych na odpowiedniki ASCII (do porównań).
_BEZ_OGONKOW = str.maketrans({
    "ą": "a", "ć": "c", "ę": "e", "ł": "l", "ń": "n",
    "ó": "o", "ś": "s", "ź": "z", "ż": "z",
    "Ą": "a", "Ć": "c", "Ę": "e", "Ł": "l", "Ń": "n",
    "Ó": "o", "Ś": "s", "Ź": "z", "Ż": "z",
})


def _uposledz(wartosc) -> str:
    """Normalizacja tekstu do porównań: strip, małe litery, bez ogonków."""
    return str(wartosc).strip().lower().translate(_BEZ_OGONKOW)


def czy_zlozenie(wartosc) -> bool:
    """True dla wariantów: złożenie, złożenia, zlozenie, zlozenia
    (bez rozróżniania wielkości liter, z polskimi znakami i bez)."""
    if puste(wartosc):
        return False
    return _uposledz(wartosc) in {"zlozenie", "zlozenia"}


def czy_blacha(wartosc) -> bool:
    """True dla: blacha, blachy (bez rozróżniania wielkości liter, po strip)."""
    if puste(wartosc):
        return False
    return _uposledz(wartosc) in {"blacha", "blachy"}


def uzupelnij_zakupy(ws, wiersz_naglowka, kolumny) -> dict:
    """Uzupełnia kolumnę ZAKUPY wartościami "ZŁOŻENIE" / "BLACHA".

    Wpisuje TYLKO w puste komórki — istniejących wartości nie nadpisuje.
    Parametr `kolumny` to dict {nazwa_lower: nr_kolumny} ze znajdz_naglowek.

    Zwraca słownik statystyk (patrz klucze na końcu funkcji).
    """
    uwagi = []

    # 1. Kolumna ZAKUPY (dodawana na końcu, gdy jej brak).
    kol_zakupy = zapewnij_kolumne(ws, wiersz_naglowka, "ZAKUPY")

    # 2. Kolumny źródłowe reguł.
    kol_stufe = kolumny.get("stufe")
    kol_zeinr = kolumny.get("zeinr")
    kol_zef = kolumny.get("zef")
    kol_zev = kolumny.get("zev")
    kol_bez = znajdz_kolumne_prefix(ws, wiersz_naglowka, "bezeichnung")

    for nazwa, kol in (("Stufe", kol_stufe), ("Zeinr", kol_zeinr),
                       ("ZEF", kol_zef), ("ZEV", kol_zev),
                       ("Bezeichnung", kol_bez)):
        if kol is None:
            uwagi.append(f"Brak kolumny {nazwa} - reguła z jej udziałem pominięta.")

    # Wczytaj dane wierszy: (wiersz, poziom Stufe, Zeinr, ZEF, ZEV, Bezeichnung).
    dane = []
    for r in range(wiersz_naglowka + 1, ws.max_row + 1):
        dane.append((
            r,
            poziom_stufe(ws.cell(r, kol_stufe).value) if kol_stufe else None,
            ws.cell(r, kol_zeinr).value if kol_zeinr else None,
            ws.cell(r, kol_zef).value if kol_zef else None,
            ws.cell(r, kol_zev).value if kol_zev else None,
            ws.cell(r, kol_bez).value if kol_bez else None,
        ))

    # 3a. Dla każdego wiersza: poziom NASTĘPNEGO wiersza z niepustym Stufe
    #     (tablica wypełniana od dołu — jak w skrypcie wzorcowym).
    nastepny_poziom = [None] * len(dane)
    ostatni = None
    for i in range(len(dane) - 1, -1, -1):
        nastepny_poziom[i] = ostatni
        if dane[i][1] is not None:
            ostatni = dane[i][1]

    # 3b. R1: pierwszy od góry wiersz z niepustym Zeinr.
    pierwszy_wiersz_zeinr = next(
        (r for r, _, zeinr, *_ in dane if not puste(zeinr)), None)

    zlozenia_istniejace = zlozenia_dodane = 0
    blachy_istniejace = blachy_dodane = 0

    for i, (r, poziom, zeinr, zef, zev, bez) in enumerate(dane):
        # --- wyznaczenie ZŁOŻENIA ---
        zlozenie = False
        if r == pierwszy_wiersz_zeinr:            # R1
            zlozenie = True
        if not puste(zef) or not puste(zev):      # R2
            zlozenie = True
        if (poziom is not None and nastepny_poziom[i] is not None
                and nastepny_poziom[i] > poziom):  # R3
            zlozenie = True

        # --- wyznaczenie BLACHY (tylko gdy wiersz nie jest złożeniem) ---
        blacha = (not zlozenie
                  and tekst(bez).upper().startswith("BLECH"))

        # 4. Wpisujemy TYLKO w puste komórki; istniejących nie nadpisujemy.
        obecna = ws.cell(r, kol_zakupy).value
        if puste(obecna):
            if zlozenie:
                ws.cell(r, kol_zakupy).value = "ZŁOŻENIE"
                zlozenia_dodane += 1
            elif blacha:
                ws.cell(r, kol_zakupy).value = "BLACHA"
                blachy_dodane += 1
        else:
            if czy_zlozenie(obecna):
                zlozenia_istniejace += 1
            elif czy_blacha(obecna):
                blachy_istniejace += 1

    # 5. Stan końcowy liczony przez czy_zlozenie/czy_blacha po wpisach.
    zlozenia_razem = blachy_razem = 0
    for r in range(wiersz_naglowka + 1, ws.max_row + 1):
        wartosc = ws.cell(r, kol_zakupy).value
        if czy_zlozenie(wartosc):
            zlozenia_razem += 1
        elif czy_blacha(wartosc):
            blachy_razem += 1

    return {
        "zlozenia_istniejace": zlozenia_istniejace,
        "zlozenia_dodane": zlozenia_dodane,
        "blachy_istniejace": blachy_istniejace,
        "blachy_dodane": blachy_dodane,
        "zlozenia_razem": zlozenia_razem,
        "blachy_razem": blachy_razem,
        "kolumna_zakupy": kol_zakupy,
        "uwagi": uwagi,
    }
