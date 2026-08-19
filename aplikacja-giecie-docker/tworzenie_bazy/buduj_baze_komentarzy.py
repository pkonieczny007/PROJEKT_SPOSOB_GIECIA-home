# -*- coding: utf-8 -*-
"""Budowa bazy podpowiedzi KOMENTARZ / INFO / KOOP z list roboczych.

Odpowiednik buduj_baze.py dla drugiej bazy. Różnice wynikają z natury danych
(zmierzonej na 110 wykazach, walidacja hold-out 2025 -> 2026):

- klucz to sama `Nazwa` (Zeinr_pPosn) — bez Material_Zlozenia;
- brane są WSZYSTKIE wiersze z czytelnym Zeinr, nie tylko BLACHA;
- wartości jednorazowe dla zlecenia (kolory RAL, ilości sztuk, korekty,
  „ocynk" w kolumnie KOOP) są ODRZUCANE, a warianty słowne sprowadzane do
  postaci dominującej — patrz aplikacja/core/podpowiedzi.py;
- przy sprzeczności wygrywa wartość NAJCZĘSTSZA (liczona w wykazach, nie
  w wierszach), a przy remisie nowszy wykaz. „Najnowszy wygrywa" wypadło
  wyraźnie gorzej w pomiarze (81.7% vs 91.8% precyzji).

Pliki źródłowe NIE są modyfikowane. Użycie:

    python buduj_baze_komentarzy.py "lista1.xlsx" ["lista2.xlsm" ...] [--wynik plik.xlsx]
    python buduj_baze_komentarzy.py --katalog ../listy_robocze
"""
import argparse
import re
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import openpyxl
from openpyxl.styles import Font

KATALOG = Path(__file__).resolve().parent
KATALOG_PROJEKTU = KATALOG.parent
sys.path.insert(0, str(KATALOG_PROJEKTU / "aplikacja"))

from core.podpowiedzi import (                                  # noqa: E402
    NAGLOWKI_BAZY,
    POLA,
    PRZEDROSTEK_BAZY,
    KOLUMNA_BAZY,
    klucz_wartosci,
    przygotuj_wartosc,
    znajdz_kolumny_zrodlowe,
)
from core.wykaz import tekst, znajdz_naglowek                   # noqa: E402

# Baza podpowiedzi ma WŁASNY katalog (nie miesza się z bazą sposobu gięcia —
# patrz aplikacja/config.py).
KATALOG_BAZY = KATALOG_PROJEKTU / "aplikacja" / "baza_komentarzy"
DOMYSLNY_WYNIK = KATALOG_BAZY / "baza_komentarzy.xlsx"


def ranga_wykazu(nazwa_pliku) -> tuple:
    """Porządek chronologiczny wykazu z jego nazwy: (rok, numer_zlecenia).

    Listy robocze nazywają się `<ROK>__<NN>. Bestellung ...__<plik>`.
    UWAGA: sortowanie po nazwie NIE jest chronologiczne ('10.' < '2.'),
    dlatego numer porządkowy parsujemy LICZBOWO.
    Plik bez rozpoznanego wzorca (np. świeży upload z UI) dostaje rangę
    najwyższą — traktujemy go jako najnowszy.
    """
    n = str(nazwa_pliku)
    dopasowanie = re.match(r"(\d{4})__(\d+)", n)
    if dopasowanie:
        return (int(dopasowanie.group(1)), int(dopasowanie.group(2)))
    rok = re.match(r"(\d{4})__", n)
    if rok:
        return (int(rok.group(1)), 0)
    return (9999, 9999)


def zbierz_wpisy(sciezka_wykazu, nazwa_zrodla=None):
    """Wiersze jednej listy roboczej -> wpisy do bazy podpowiedzi.

    Zwraca (wpisy, uwagi). Wpis = jeden wiersz wykazu z co najmniej jedną
    użyteczną wartością; wartości są już po filtrze szumu i kanonizacji.
    Wykaz otwierany read-only + data_only — plik źródłowy nietknięty.
    """
    sciezka_wykazu = Path(sciezka_wykazu)
    zrodlo = Path(nazwa_zrodla).stem if nazwa_zrodla else sciezka_wykazu.stem
    uwagi = []
    wb = openpyxl.load_workbook(sciezka_wykazu, data_only=True, read_only=False)
    try:
        ws = wb.worksheets[0]
        wiersz_nag, kolumny = znajdz_naglowek(ws, ["zeinr"])
        if wiersz_nag is None:
            raise ValueError(f"{sciezka_wykazu.name}: brak nagłówka z kolumną "
                             "'Zeinr' w pierwszych 30 wierszach pierwszej karty.")

        kol_zeinr = kolumny["zeinr"]
        kol_posn = kolumny.get("posn")
        kol_zakupy = kolumny.get("zakupy")
        zrodlowe = znajdz_kolumny_zrodlowe(ws, wiersz_nag)
        if not zrodlowe:
            raise ValueError(f"{sciezka_wykazu.name}: brak kolumn KOMENTARZ / "
                             "INFO / KOOP-USŁUGA — to nie jest przerobiony wykaz "
                             "(np. surowy BOM z SAP).")
        brakujace = [p for p in POLA if p not in zrodlowe]
        if brakujace:
            uwagi.append(f"{sciezka_wykazu.name}: brak kolumn {', '.join(brakujace)}.")
        if kol_posn is None:
            uwagi.append(f"{sciezka_wykazu.name}: brak kolumny Posn — "
                         "Nazwa bez numeru pozycji.")

        wpisy = []
        formuly = 0
        for r in range(wiersz_nag + 1, ws.max_row + 1):
            zeinr = tekst(ws.cell(r, kol_zeinr).value)
            if not zeinr:
                continue
            if zeinr.startswith("="):
                formuly += 1
                continue
            wartosci = {}
            usuwana = False
            for pole, kol in zrodlowe.items():
                wartosc, flaga = przygotuj_wartosc(pole, ws.cell(r, kol).value)
                if wartosc:
                    wartosci[pole] = wartosc
                usuwana = usuwana or flaga
            if not wartosci and not usuwana:
                continue
            posn = tekst(ws.cell(r, kol_posn).value) if kol_posn else ""
            wpisy.append({
                "wykaz": zrodlo,
                "Zeinr": zeinr,
                "Posn": posn,
                "Nazwa": f"{zeinr}_p{posn}",
                "ZAKUPY": tekst(ws.cell(r, kol_zakupy).value) if kol_zakupy else "",
                "wartosci": wartosci,
                "USUWANA": usuwana,
            })
    finally:
        wb.close()

    if formuly:
        uwagi.append(f"{sciezka_wykazu.name}: pominięto {formuly} wierszy "
                     "z formułą bez zapamiętanej wartości w kolumnie Zeinr.")
    return wpisy, uwagi


def scal_wpisy(listy_wpisow):
    """Wpisy wierszowe -> po jednym rekordzie na klucz `Nazwa`.

    Dla każdego pola liczymy, w ILU WYKAZACH wystąpiła dana wartość (a nie
    w ilu wierszach — jeden wykaz potrafi powtórzyć tę samą pozycję).
    Wygrywa wartość z największą liczbą wykazów; remis rozstrzyga nowszy
    wykaz (ranga z nazwy pliku).

    Zliczamy BEZ ROZRÓŻNIANIA WIELKOŚCI LITER („kooperacja" i „KOOPERACJA" to
    ta sama wartość), a jako brzmienie podpowiedzi bierzemy zapis najczęściej
    spotykany w wykazach.
    """
    # nazwa -> pole -> klucz_porownawczy -> {"wykazy": set, "ranga": max,
    #                                        "zapisy": {oryginał: liczba}}
    zebrane = defaultdict(lambda: defaultdict(dict))
    # (pole, klucz_porownawczy) -> {oryginał: liczba} w CAŁEJ bazie — żeby ta
    # sama wartość miała wszędzie jedną pisownię, a nie raz „kooperacja",
    # raz „KOOPERACJA" (zależnie od tego, kto wypełniał dany wykaz)
    zapisy_globalne = defaultdict(lambda: defaultdict(int))
    meta = {}
    for wpisy in listy_wpisow:
        for wpis in wpisy:
            nazwa = wpis["Nazwa"]
            ranga = ranga_wykazu(wpis["wykaz"])
            m = meta.setdefault(nazwa, {"Zeinr": wpis["Zeinr"], "Posn": wpis["Posn"],
                                        "ZAKUPY": {}, "USUWANA": False,
                                        "ranga": ranga, "wykaz": wpis["wykaz"]})
            m["USUWANA"] = m["USUWANA"] or wpis["USUWANA"]
            if wpis["ZAKUPY"]:
                m["ZAKUPY"][wpis["ZAKUPY"]] = m["ZAKUPY"].get(wpis["ZAKUPY"], 0) + 1
            if ranga > m["ranga"]:
                m["ranga"] = ranga
                m["wykaz"] = wpis["wykaz"]
            for pole, wartosc in wpis["wartosci"].items():
                klucz = klucz_wartosci(wartosc)
                dane = zebrane[nazwa][pole].setdefault(
                    klucz, {"wykazy": set(), "ranga": ranga, "klucz": klucz})
                dane["wykazy"].add(wpis["wykaz"])
                dane["ranga"] = max(dane["ranga"], ranga)
                zapisy_globalne[(pole, klucz)][wartosc] += 1

    rekordy = []
    konflikty = 0
    for nazwa, m in meta.items():
        rekord = {
            "wykaz": m["wykaz"],
            "Zeinr": m["Zeinr"],
            "Posn": m["Posn"],
            "Nazwa": nazwa,
            "ZAKUPY": max(m["ZAKUPY"], key=m["ZAKUPY"].get) if m["ZAKUPY"] else "",
            "FLAGA_USUWANA": "TAK" if m["USUWANA"] else "",
        }
        for pole in POLA:
            warianty = zebrane[nazwa].get(pole, {})
            kol = KOLUMNA_BAZY[pole]
            przedrostek = PRZEDROSTEK_BAZY[pole]
            if not warianty:
                rekord[kol] = ""
                rekord[f"{przedrostek}_wykazow"] = ""
                rekord[f"{przedrostek}_warianty"] = ""
                continue
            uszeregowane = sorted(
                warianty.values(),
                key=lambda dane: (len(dane["wykazy"]), dane["ranga"]),
                reverse=True)

            def brzmienie(dane, pole=pole):
                """Zapis najczęściej spotykany w CAŁEJ bazie (np. wszędzie
                'kooperacja', nie raz 'kooperacja', raz 'KOOPERACJA')."""
                zapisy = zapisy_globalne[(pole, dane["klucz"])]
                return max(zapisy, key=zapisy.get)

            zwyciezca = uszeregowane[0]
            rekord[kol] = brzmienie(zwyciezca)
            rekord[f"{przedrostek}_wykazow"] = len(zwyciezca["wykazy"])
            reszta = [f"{brzmienie(d)}({len(d['wykazy'])})" for d in uszeregowane[1:]]
            rekord[f"{przedrostek}_warianty"] = "; ".join(reszta)
            if reszta:
                konflikty += 1
        rekordy.append(rekord)

    rekordy.sort(key=lambda r: r["Nazwa"])
    return rekordy, konflikty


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


def zapisz_baze(rekordy, sciezka_wyniku, zrodla, uwagi):
    """Nowy plik bazy: arkusz danych + arkusz 'raport' (źródła, uwagi)."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Arkusz1"
    pogrubienie = Font(bold=True)
    for c, naglowek in enumerate(NAGLOWKI_BAZY, 1):
        ws.cell(1, c, naglowek).font = pogrubienie
    for r, rekord in enumerate(rekordy, 2):
        for c, naglowek in enumerate(NAGLOWKI_BAZY, 1):
            ws.cell(r, c).value = rekord.get(naglowek, "")

    raport = wb.create_sheet("raport")
    raport.cell(1, 1, "Baza podpowiedzi KOMENTARZ / INFO / KOOP").font = pogrubienie
    raport.cell(2, 1).value = f"zbudowano: {datetime.now():%Y-%m-%d %H:%M}"
    raport.cell(3, 1).value = f"kluczy (Nazwa): {len(rekordy)}"
    w = 5
    raport.cell(w, 1, "Źródła (pierwsza karta każdego pliku)").font = pogrubienie
    w += 1
    for zrodlo, ile in zrodla:
        raport.cell(w, 1).value = zrodlo
        raport.cell(w, 2).value = ile
        w += 1
    w += 1
    raport.cell(w, 1, "Uwagi").font = pogrubienie
    w += 1
    for uwaga in (uwagi or ["(brak)"]):
        raport.cell(w, 1).value = uwaga
        w += 1

    sciezka_wyniku = wolna_nazwa(sciezka_wyniku)
    sciezka_wyniku.parent.mkdir(parents=True, exist_ok=True)
    wb.save(sciezka_wyniku)
    return sciezka_wyniku


def buduj_baze(pliki_wykazow, sciezka_wyniku=None, pomijaj_bledy=True):
    """Pełna budowa bazy podpowiedzi z listy plików. Zwraca raport (dict)."""
    listy_wpisow = []
    zrodla = []
    uwagi = []
    odrzucone = []
    for plik in pliki_wykazow:
        try:
            wpisy, uwagi_pliku = zbierz_wpisy(plik)
        except Exception as wyjatek:  # noqa: BLE001 — jeden zły plik nie psuje budowy
            if not pomijaj_bledy:
                raise
            odrzucone.append(f"{Path(plik).name}: {wyjatek}")
            continue
        listy_wpisow.append(wpisy)
        zrodla.append((Path(plik).name, len(wpisy)))
        uwagi.extend(uwagi_pliku)

    rekordy, konflikty = scal_wpisy(listy_wpisow)
    for odrzucony in odrzucone:
        uwagi.append(f"ODRZUCONO: {odrzucony}")

    sciezka_wyniku = Path(sciezka_wyniku) if sciezka_wyniku else DOMYSLNY_WYNIK
    zapisano = zapisz_baze(rekordy, sciezka_wyniku, zrodla, uwagi)

    z_wartoscia = {pole: sum(1 for r in rekordy if r[KOLUMNA_BAZY[pole]])
                   for pole in POLA}
    return {
        "zrodla": zrodla,
        "plikow": len(zrodla),
        "odrzucone": odrzucone,
        "kluczy": len(rekordy),
        "z_komentarzem": z_wartoscia["KOMENTARZ"],
        "z_info": z_wartoscia["INFO"],
        "z_koop": z_wartoscia["KOOP"],
        "flagi_usuwana": sum(1 for r in rekordy if r["FLAGA_USUWANA"]),
        "konflikty": konflikty,
        "uwagi": uwagi,
        "plik": str(zapisano),
    }


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(
        description="Budowa bazy podpowiedzi KOMENTARZ/INFO/KOOP z list roboczych.")
    parser.add_argument("pliki", nargs="*", help="listy robocze (.xlsx/.xlsm)")
    parser.add_argument("--katalog", default=None,
                        help="katalog z listami roboczymi (bierze wszystkie .xlsx/.xlsm)")
    parser.add_argument("--wynik", default=None,
                        help=f"plik wynikowy (domyślnie {DOMYSLNY_WYNIK})")
    args = parser.parse_args()

    pliki = [Path(p) for p in args.pliki]
    if args.katalog:
        pliki += sorted(p for p in Path(args.katalog).iterdir()
                        if p.suffix.lower() in (".xlsx", ".xlsm")
                        and not p.name.startswith("~$"))
    if not pliki:
        parser.error("podaj pliki albo --katalog")

    print(f"Wykazów do przetworzenia: {len(pliki)}")
    raport = buduj_baze(pliki, args.wynik)
    print(f"Plików wczytanych: {raport['plikow']}, odrzuconych: {len(raport['odrzucone'])}")
    print(f"Kluczy (Nazwa): {raport['kluczy']}")
    print(f"  z komentarzem : {raport['z_komentarzem']}")
    print(f"  z INFO        : {raport['z_info']}")
    print(f"  z KOOP/USŁUGA : {raport['z_koop']}")
    print(f"  flaga usuwana : {raport['flagi_usuwana']}")
    print(f"Kluczy z wariantami alternatywnymi: {raport['konflikty']}")
    for uwaga in raport["uwagi"]:
        print(f"UWAGA: {uwaga}")
    print(f"Zapisano: {raport['plik']}")
