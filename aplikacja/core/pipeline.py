# -*- coding: utf-8 -*-
"""Orkiestracja pełnej analizy wykazu — kroki 1-6 z "opisu tworzenia wartości".

Wynik jest zawsze KOPIĄ wykazu wejściowego (oryginał nietknięty).
Moduł można uruchomić także poza web UI:

    python -m core.pipeline "wykaz.xlsx" ["wynik.xlsx"]
"""
import shutil
import time
from pathlib import Path

import openpyxl

from . import baza as m_baza
from . import podpowiedzi as m_podpowiedzi
from . import propozycje as m_propozycje
from .prawe_lewe import wypelnij_prawe_lewe
from .wykaz import puste, zapewnij_kolumne, znajdz_kolumne_prefix, znajdz_naglowek
from .zakupy import uzupelnij_zakupy
from .zlozenia_kontekst import wypelnij_kontekst_zlozen

KATALOG_APLIKACJI = Path(__file__).resolve().parents[1]
KATALOG_PROJEKTU = KATALOG_APLIKACJI.parent
DOMYSLNE_ELEMENTY = KATALOG_APLIKACJI / "dane" / "elementy1.xlsx"
# Baza to KATALOG: czytane są wszystkie pliki baza_sposobu_giecia*.xlsx/xlsm
# z jego wierzchu (podfoldery = backupy, pomijane). Można też wskazać
# pojedynczy plik — wczytaj_baze przyjmuje jedno i drugie.
DOMYSLNA_BAZA = KATALOG_APLIKACJI / "baza"
# Baza podpowiedzi ma WŁASNY katalog (nie miesza się z bazą gięcia — patrz
# config.py). Też może być katalogiem albo pojedynczym plikiem.
DOMYSLNA_BAZA_KOMENTARZY = KATALOG_APLIKACJI / "baza_komentarzy"


def _utrwal_wartosci_formul(sciezka, ws):
    """Zamienia formuły na pierwszej karcie na ich obliczone wartości.

    W wykazach zdarzają się formuły (np. Zeinr wpisany jako "=M2" z wiersza
    wyżej) — openpyxl zwraca wtedy tekst formuły, nie wartość, co psuło
    tworzenie Nazwy i propozycji. Wartości pobierane są z cache Excela
    (data_only=True); formuła bez zapamiętanej wartości zostaje bez zmian.
    Zwraca (ile_zamienionych, ile_bez_wartosci)."""
    wb_dane = openpyxl.load_workbook(sciezka, data_only=True)
    ws_dane = wb_dane.worksheets[0]
    ile = bez_wartosci = 0
    for wiersz in ws.iter_rows():
        for komorka in wiersz:
            v = komorka.value
            czy_formula = (isinstance(v, str) and v.startswith("=")) or \
                type(v).__name__ == "ArrayFormula"
            if not czy_formula:
                continue
            wartosc = ws_dane.cell(komorka.row, komorka.column).value
            if wartosc is not None:
                komorka.value = wartosc
                ile += 1
            else:
                bez_wartosci += 1
    wb_dane.close()
    return ile, bez_wartosci


def przetworz_wykaz(sciezka_wejsciowa, sciezka_wynikowa,
                    sciezka_elementy=None, sciezka_bazy=None,
                    sciezka_bazy_komentarzy=None):
    """Pełna analiza: ZAKUPY -> propozycje -> kontekst złożeń -> prawe/lewe
    -> baza sposobu gięcia -> podpowiedzi komentarzy. Zwraca raport (dict).

    `sciezka_bazy` i `sciezka_bazy_komentarzy` to DWA ODDZIELNE katalogi —
    każda baza mieszka u siebie."""
    start = time.time()
    wejscie = Path(sciezka_wejsciowa)
    wynik = Path(sciezka_wynikowa)
    sciezka_elementy = Path(sciezka_elementy or DOMYSLNE_ELEMENTY)
    sciezka_bazy = Path(sciezka_bazy or DOMYSLNA_BAZA)
    sciezka_bazy_komentarzy = Path(sciezka_bazy_komentarzy
                                   or DOMYSLNA_BAZA_KOMENTARZY)
    uwagi = []

    wynik.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(wejscie, wynik)
    wb = openpyxl.load_workbook(wynik, keep_vba=(wynik.suffix.lower() == ".xlsm"))
    ws = wb.worksheets[0]

    ile_formul, formuly_bez_wartosci = _utrwal_wartosci_formul(wynik, ws)
    if ile_formul:
        uwagi.append(f"Zamieniono {ile_formul} formuł na obliczone wartości "
                     "(pierwsza karta).")
    if formuly_bez_wartosci:
        uwagi.append(f"UWAGA: {formuly_bez_wartosci} formuł bez zapamiętanej "
                     "wartości (plik nieprzeliczony w Excelu?) — pozostawiono "
                     "formuły, ich wiersze mogą być pominięte w analizie.")

    wiersz_nag, kolumny = znajdz_naglowek(ws, ["zeinr"])
    if wiersz_nag is None:
        raise ValueError("Nie znaleziono nagłówka z kolumną 'Zeinr' w pierwszych "
                         "30 wierszach pierwszej karty wykazu.")

    kol_zeinr = kolumny["zeinr"]
    kol_posn = kolumny.get("posn")
    kol_material = kolumny.get("material")
    kol_bezeichnung = znajdz_kolumne_prefix(ws, wiersz_nag, "bezeichnung")
    if kol_posn is None:
        uwagi.append("Brak kolumny Posn — Nazwa pozycji powstanie bez numeru pozycji.")
    if kol_material is None:
        uwagi.append("Brak kolumny Material — Material_Zlozenia pozostanie puste.")

    # KROK 1: ZAKUPY (ZŁOŻENIE + BLACHA — reguły z testów)
    st_zakupy = uzupelnij_zakupy(ws, wiersz_nag, kolumny)
    kol_zakupy = st_zakupy["kolumna_zakupy"]
    uwagi.extend(st_zakupy.get("uwagi", []))

    # kolumny wynikowe (układ zgodny z plikiem przykładowym z testów);
    # "Nazwa" szukana z dokładną wielkością liter, żeby nie trafić w roboczą
    # kolumnę "NAZWA" z formułami
    kol_nazwa = zapewnij_kolumne(ws, wiersz_nag, "Nazwa", exact_case=True)
    kol_propozycja = zapewnij_kolumne(ws, wiersz_nag, "propozycja")
    kol_technologia = zapewnij_kolumne(ws, wiersz_nag, "propozycja_technologii")
    kol_mz = zapewnij_kolumne(ws, wiersz_nag, "Material_Zlozenia")
    kol_sposob = zapewnij_kolumne(ws, wiersz_nag, "sposób gięcia", aliasy=["sposob giecia"])
    # kod P/L/PL trafia do istniejącej kolumny "DODATKOWA KOLUMNA" (nie do "Gięcie")
    kol_kod_giecia = zapewnij_kolumne(ws, wiersz_nag, "DODATKOWA KOLUMNA",
                                      aliasy=["dodatkowa kolumna"])
    kol_status = zapewnij_kolumne(ws, wiersz_nag, "sprawdzenie")
    kol_pl = zapewnij_kolumne(ws, wiersz_nag, "PL_z_propozycji")
    kol_kierunek = zapewnij_kolumne(ws, wiersz_nag, "kierunek_wg_zlozenia")
    kol_uwagi = zapewnij_kolumne(ws, wiersz_nag, "uwagi_giecia")
    # opis "sposób gięcia" wprost z bazy (stare ilości, referencja) — tworzona
    # tuż przed Bezeichnung_Zlozenia
    kol_z_bazy = zapewnij_kolumne(ws, wiersz_nag, "sposób gięcia_z_bazy",
                                  aliasy=["sposob giecia_z_bazy"])
    # kolumny źródłowe technologa (KOMENTARZ/INFO/KOOP) — SZUKANE ZANIM
    # dołożymy własne kolumny "propozycja ...", żeby ich nie pomylić
    kol_zrodlowe_podpowiedzi = m_podpowiedzi.znajdz_kolumny_zrodlowe(ws, wiersz_nag)
    kol_podpowiedzi = {
        pole: zapewnij_kolumne(ws, wiersz_nag, nazwa)
        for pole, nazwa in m_podpowiedzi.KOLUMNY_WYNIKOWE.items()
    }
    kol_uwagi_podpowiedzi = zapewnij_kolumne(ws, wiersz_nag,
                                             m_podpowiedzi.KOLUMNA_UWAG)
    # Bezeichnung_Zlozenia zawsze jako OSTATNIA kolumna (przed rozbiciem od BX)
    # — długi tekst nie zasłania kolumn wynikowych
    kol_bz = zapewnij_kolumne(ws, wiersz_nag, "Bezeichnung_Zlozenia")

    # kolumny ilości do przeliczenia sposobu gięcia (ILOŚĆ DO WYKONANIA ma
    # pierwszeństwo nad Anz., gdy istnieje)
    kol_anz = kolumny.get("anz.") or kolumny.get("anz")
    kol_ilosc = None
    for nazwa_kol, idx in kolumny.items():
        znorm = (nazwa_kol.replace("ł", "l").replace("ś", "s")
                 .replace("ć", "c").replace("ż", "z").replace("ó", "o"))
        if "ilosc do wykonania" in znorm:
            kol_ilosc = idx
            break

    # KROK 2: propozycje z elementy1.xlsx + rozbicie od BX + technologia
    elementy_df = None
    if sciezka_elementy.exists():
        elementy_df = m_propozycje.wczytaj_elementy(sciezka_elementy)
    else:
        uwagi.append(f"Brak pliku elementów ({sciezka_elementy}) — "
                     "propozycje nie zostały dopasowane.")
    st_propozycje = m_propozycje.dopasuj_propozycje(
        ws, wiersz_nag, kol_zakupy, kol_zeinr, kol_posn,
        kol_nazwa, kol_propozycja, elementy_df)
    m_propozycje.rozbij_propozycje(ws, wiersz_nag, kol_propozycja)
    st_technologia = m_propozycje.technologia_z_propozycji(
        ws, wiersz_nag, kol_propozycja, kol_technologia)

    # KROK 3: Material_Zlozenia / Bezeichnung_Zlozenia
    wypelnij_kontekst_zlozen(ws, wiersz_nag, kol_zakupy, kol_material,
                             kol_bezeichnung, kol_mz, kol_bz)

    # KROK 4: prawe/lewe (w tym rysunki wielopozycyjne — pozycja określa stronę)
    st_pl = wypelnij_prawe_lewe(ws, wiersz_nag, kol_zakupy, kol_zeinr, kol_posn,
                                kol_propozycja, kol_mz, kol_pl, kol_kierunek)

    # KROK 5-6: baza sposobu gięcia + statusy (w tym przypadek PL)
    baza = {}
    if sciezka_bazy.is_dir():
        pliki_bazy = m_baza.znajdz_pliki_bazy(sciezka_bazy)
    else:
        pliki_bazy = [sciezka_bazy] if sciezka_bazy.exists() else []
    if pliki_bazy:
        baza = m_baza.wczytaj_bazy(pliki_bazy)
        uwagi.append(f"Baza sposobu gięcia: {len(baza)} kluczy z plików: "
                     + ", ".join(p.name for p in pliki_bazy) + ".")
    else:
        uwagi.append(f"Brak plików bazy ({sciezka_bazy}) — "
                     "sposób gięcia nie został uzupełniony.")
    st_bazy = m_baza.zastosuj_baze(
        ws, wiersz_nag, baza, kol_zakupy, kol_nazwa, kol_mz,
        kol_propozycja, kol_technologia, kol_pl,
        kol_sposob, kol_z_bazy, kol_kod_giecia, kol_status, kol_uwagi,
        kol_anz=kol_anz, kol_ilosc=kol_ilosc,
        pl_wielopozycyjne=st_pl["wielopozycyjne"])

    # KROK 7: podpowiedzi KOMENTARZ / INFO / KOOP z drugiej bazy
    # (baza_komentarzy*.xlsx we WŁASNYM katalogu; klucz to sama Nazwa,
    # dotyczy WSZYSTKICH wierszy z Zeinr, nie tylko blach)
    if sciezka_bazy_komentarzy.is_dir():
        pliki_podpowiedzi = m_podpowiedzi.znajdz_pliki_bazy(sciezka_bazy_komentarzy)
    elif sciezka_bazy_komentarzy.exists():
        pliki_podpowiedzi = [sciezka_bazy_komentarzy]
    else:
        pliki_podpowiedzi = []
    if pliki_podpowiedzi:
        baza_podpowiedzi = m_podpowiedzi.wczytaj_bazy(pliki_podpowiedzi)
        uwagi.append(f"Baza podpowiedzi: {len(baza_podpowiedzi)} kluczy z plików: "
                     + ", ".join(p.name for p in pliki_podpowiedzi) + ".")
        st_podpowiedzi = m_podpowiedzi.zastosuj_podpowiedzi(
            ws, wiersz_nag, baza_podpowiedzi, kol_zeinr, kol_posn,
            kol_podpowiedzi, kol_uwagi_podpowiedzi,
            kolumny_zrodlowe=kol_zrodlowe_podpowiedzi)
    else:
        st_podpowiedzi = {"wierszy_z_podpowiedzia": 0, "komentarz": 0, "info": 0,
                          "koop": 0, "flagi_usuwana": 0, "rozbieznosci": 0,
                          "bez_trafienia": 0}
        uwagi.append(f"Brak plików bazy podpowiedzi "
                     f"({m_podpowiedzi.PREFIKS_BAZY}*.xlsx w "
                     f"{sciezka_bazy_komentarzy}) — kolumny propozycji "
                     "komentarzy zostały puste.")

    wb.save(wynik)

    # liczymy tylko wiersze z danymi (na końcu wykazów bywają tysiące
    # pustych, sformatowanych wierszy)
    wiersze_z_danymi = sum(
        1 for r in range(wiersz_nag + 1, ws.max_row + 1)
        if not puste(ws.cell(r, kol_zeinr).value)
        or (kol_material and not puste(ws.cell(r, kol_material).value))
        or (kolumny.get("stufe") and not puste(ws.cell(r, kolumny["stufe"]).value)))

    return {
        "plik": wejscie.name,
        "wierszy": wiersze_z_danymi,
        "zlozenia": st_zakupy["zlozenia_razem"],
        "blachy": st_zakupy["blachy_razem"],
        "propozycje_dopasowane": st_propozycje["dopasowane"],
        "technologia_giecie": st_technologia["giecie"],
        "z_bazy_sprawdzone": st_bazy["z_bazy"],
        "z_propozycji_pl": st_bazy["z_propozycji_pl"],
        "do_sprawdzenia": st_bazy["do_sprawdzenia"],
        "brak_propozycji": st_bazy["brak_propozycji"],
        "pl_z_propozycji": st_pl["pl_z_propozycji"],
        "podpowiedzi_wierszy": st_podpowiedzi["wierszy_z_podpowiedzia"],
        "podpowiedzi_komentarz": st_podpowiedzi["komentarz"],
        "podpowiedzi_info": st_podpowiedzi["info"],
        "podpowiedzi_koop": st_podpowiedzi["koop"],
        "podpowiedzi_flagi": st_podpowiedzi["flagi_usuwana"],
        "podpowiedzi_rozbieznosci": st_podpowiedzi["rozbieznosci"],
        "uwagi": uwagi,
        "czas_s": round(time.time() - start, 1),
    }


if __name__ == "__main__":
    import json
    import sys
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) < 2:
        print("Użycie: python -m core.pipeline <wykaz.xlsx|xlsm> [wynik.xlsx]")
        sys.exit(1)
    we = Path(sys.argv[1])
    wy = Path(sys.argv[2]) if len(sys.argv) > 2 else \
        we.with_name(we.stem + "_SPOSOB_GIECIA" + we.suffix)
    raport = przetworz_wykaz(we, wy)
    print(json.dumps(raport, ensure_ascii=False, indent=2))
    print(f"Zapisano: {wy}")
