# -*- coding: utf-8 -*-
"""Moduł WGRAJ DO BAZY PODPOWIEDZI (KOMENTARZ / INFO / KOOP).

Odpowiednik core/wgrywanie.py dla drugiej bazy. Z przesłanego, przerobionego
wykazu buduje NOWY plik bazy w katalogu bazy:

    baza_komentarzy_wgranie_<DDMMRRRR>.xlsx

Plik zaczyna się od "baza_komentarzy", więc analiza od razu go widzi
(core/podpowiedzi.py: znajdz_pliki_bazy). Wykaz wsadowy pozostaje nietknięty.

Przy odczycie wygrywa NAJNOWSZY plik bazy — świeże wgranie nadpisuje więc
dużą bazę dla swoich kluczy (per pole). Jest to celowe: wgrywasz wykaz,
bo zawiera aktualną decyzję technologa. Gdy chcesz wrócić do rozstrzygania
większością, przebuduj bazę od zera skryptem
tworzenie_bazy/buduj_baze_komentarzy.py.

Logika zbierania wpisów jest współdzielona z tym właśnie skryptem
(jedno źródło prawdy).
"""
import sys
import time
from datetime import datetime
from pathlib import Path

from .podpowiedzi import (
    KOLUMNA_BAZY,
    POLA,
    klucz_wartosci,
    wczytaj_bazy,
    znajdz_pliki_bazy,
)

KATALOG_APLIKACJI = Path(__file__).resolve().parents[1]
KATALOG_PROJEKTU = KATALOG_APLIKACJI.parent
# WŁASNY katalog bazy podpowiedzi — rozdzielony od bazy sposobu gięcia.
KATALOG_BAZY = KATALOG_APLIKACJI / "baza_komentarzy"
KATALOG_NARZEDZI = KATALOG_PROJEKTU / "tworzenie_bazy"

sys.path.insert(0, str(KATALOG_NARZEDZI))
from buduj_baze_komentarzy import (  # noqa: E402
    scal_wpisy,
    zapisz_baze,
    zbierz_wpisy,
)


def wgraj_do_bazy_komentarzy(sciezka_wykazu, katalog_bazy=None, nazwa_zrodla=None):
    """Buduje plik bazy podpowiedzi z jednego pliku wsadowego. Zwraca raport.

    `nazwa_zrodla` — oryginalna nazwa pliku do kolumny `wykaz` (upload dostaje
    w nazwie znacznik czasu, który nie powinien trafić do bazy).
    Gdy wykaz nie zawiera żadnego wpisu, plik bazy NIE powstaje.
    """
    start = time.time()
    sciezka_wykazu = Path(sciezka_wykazu)
    katalog_bazy = Path(katalog_bazy) if katalog_bazy else KATALOG_BAZY
    zrodlo = nazwa_zrodla or sciezka_wykazu.name

    wpisy, uwagi = zbierz_wpisy(sciezka_wykazu, nazwa_zrodla=zrodlo)
    rekordy, konflikty_w_pliku = scal_wpisy([wpisy])
    if konflikty_w_pliku:
        uwagi.append(f"{konflikty_w_pliku} kluczy ma w tym wykazie więcej niż "
                     "jedną wartość — wybrano najczęstszą, resztę zapisano "
                     "w kolumnie wariantów.")

    # porównanie z bazą już obecną w katalogu (zanim powstanie nowy plik)
    pliki_bazy = znajdz_pliki_bazy(katalog_bazy)
    istniejaca = wczytaj_bazy(pliki_bazy) if pliki_bazy else {}
    nowe_klucze = nowe_wartosci = znane = zmiany = 0
    for rekord in rekordy:
        wpis_bazy = istniejaca.get(rekord["Nazwa"])
        if wpis_bazy is None:
            nowe_klucze += 1
            continue
        for pole in POLA:
            wartosc = rekord[KOLUMNA_BAZY[pole]]
            if not wartosc:
                continue
            w_bazie = wpis_bazy.get(pole)
            if w_bazie is None:
                nowe_wartosci += 1
            elif klucz_wartosci(w_bazie[0]) == klucz_wartosci(wartosc):
                znane += 1
            else:
                zmiany += 1
                uwagi.append(f"ZMIANA {pole}: {rekord['Nazwa']} — w bazie "
                             f"„{w_bazie[0]}”, we wgraniu „{wartosc}” "
                             "(nowszy plik wygra przy odczycie).")

    zapisano = None
    if rekordy:
        data = datetime.now().strftime("%d%m%Y")
        cel = katalog_bazy / f"baza_komentarzy_wgranie_{data}.xlsx"
        zapisano = zapisz_baze(rekordy, cel, [(zrodlo, len(rekordy))], uwagi)
    else:
        uwagi.append("Wykaz nie zawiera żadnych wartości KOMENTARZ / INFO / "
                     "KOOP nadających się do bazy — plik bazy nie powstał.")

    return {
        "plik": zrodlo,
        "wpisow": len(rekordy),
        "nowe_klucze": nowe_klucze,
        "nowe_wartosci": nowe_wartosci,
        "znane": znane,
        "zmiany": zmiany,
        "plikow_bazy_przed": len(pliki_bazy),
        "kluczy_bazy_przed": len(istniejaca),
        "uwagi": uwagi,
        "plik_bazy": zapisano.name if zapisano else None,
        "sciezka_bazy": str(zapisano) if zapisano else None,
        "czas_s": round(time.time() - start, 1),
    }
