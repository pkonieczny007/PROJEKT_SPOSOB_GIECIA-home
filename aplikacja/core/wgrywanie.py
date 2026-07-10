# -*- coding: utf-8 -*-
"""Moduł WGRAJ DO BAZY (Etap 3 w aplikacji).

Z przesłanego, przerobionego wykazu (wiersze BLACHA z wypełnioną kolumną
"sposób gięcia") buduje NOWY plik bazy w katalogu bazy:

    baza_sposobu_giecia_wgranie_<DDMMRRRR>.xlsx   (np. ..._wgranie_10072026)

Przy kolizji nazwy powstaje przyrostek _2, _3... Plik zaczyna się od
"baza_sposobu_giecia", więc aplikacja od razu widzi go przy przeszukiwaniu
katalogu bazy (core/baza.py: znajdz_pliki_bazy). Plik wsadowy pozostaje
nietknięty.

Logika zbierania wpisów jest współdzielona z narzędziem CLI
tworzenie_bazy/buduj_baze.py (jedno źródło prawdy dla Etapu 3).
"""
import sys
import time
from datetime import datetime
from pathlib import Path

from .baza import wczytaj_bazy, znajdz_pliki_bazy

KATALOG_APLIKACJI = Path(__file__).resolve().parents[1]
KATALOG_PROJEKTU = KATALOG_APLIKACJI.parent
KATALOG_BAZY = KATALOG_APLIKACJI / "baza"
# narzędzia budowy bazy (buduj_baze.py) mieszkają w tworzenie_bazy/
KATALOG_NARZEDZI = KATALOG_PROJEKTU / "tworzenie_bazy"

sys.path.insert(0, str(KATALOG_NARZEDZI))
from buduj_baze import (  # noqa: E402
    SCHEMAT,
    naglowki_ze_schematu,
    scal_wpisy,
    zapisz_baze,
    zbierz_wpisy,
)


def wgraj_do_bazy(sciezka_wykazu, katalog_bazy=None, nazwa_zrodla=None):
    """Buduje plik bazy z jednego pliku wsadowego. Zwraca raport (dict).

    `nazwa_zrodla` — oryginalna nazwa pliku do kolumny `wykaz` (upload
    dostaje znacznik czasu w nazwie, który nie powinien trafić do bazy).
    Gdy wykaz nie zawiera żadnego wpisu, plik bazy NIE powstaje.
    """
    start = time.time()
    sciezka_wykazu = Path(sciezka_wykazu)
    katalog_bazy = Path(katalog_bazy) if katalog_bazy else KATALOG_BAZY
    zrodlo = nazwa_zrodla or sciezka_wykazu.name

    wpisy, uwagi = zbierz_wpisy(sciezka_wykazu)
    for wpis in wpisy:
        wpis["wykaz"] = Path(zrodlo).stem
    wpisy, duplikaty, konflikty = scal_wpisy([wpisy])
    if duplikaty:
        uwagi.append(f"Scalono {duplikaty} zdublowanych kluczy w pliku "
                     "wsadowym — pierwszy wpis wygrywa.")
    uwagi.extend(konflikty)

    # porównanie z bazą już obecną w katalogu (zanim powstanie nowy plik)
    pliki_bazy = znajdz_pliki_bazy(katalog_bazy)
    istniejaca = wczytaj_bazy(pliki_bazy) if pliki_bazy else {}
    nowe = znane = konflikty_z_baza = 0
    for wpis in wpisy:
        klucz = (wpis["Nazwa"], wpis["Material_Zlozenia"])
        trafienie = istniejaca.get(klucz)
        if trafienie is None:
            nowe += 1
        elif trafienie[1] == wpis["baza_sposobu_giecia"]:
            znane += 1
        else:
            konflikty_z_baza += 1
            uwagi.append(f"KONFLIKT z bazą: {klucz[0]} / {klucz[1]} — "
                         f"w bazie '{trafienie[1]}', we wgraniu "
                         f"'{wpis['baza_sposobu_giecia']}' (nowszy plik "
                         "wygra przy odczycie).")

    zapisano = None
    if wpisy:
        data = datetime.now().strftime("%d%m%Y")
        cel = katalog_bazy / f"baza_sposobu_giecia_wgranie_{data}.xlsx"
        zapisano = zapisz_baze(wpisy, naglowki_ze_schematu(SCHEMAT), cel,
                               [(zrodlo, len(wpisy))], uwagi)
    else:
        uwagi.append("Plik wsadowy nie zawiera wierszy BLACHA z wypełnionym "
                     "'sposób gięcia' — plik bazy nie powstał.")

    return {
        "plik": zrodlo,
        "wpisow": len(wpisy),
        "nowe": nowe,
        "znane": znane,
        "konflikty_z_baza": konflikty_z_baza,
        "plikow_bazy_przed": len(pliki_bazy),
        "kluczy_bazy_przed": len(istniejaca),
        "uwagi": uwagi,
        "plik_bazy": zapisano.name if zapisano else None,
        "sciezka_bazy": str(zapisano) if zapisano else None,
        "czas_s": round(time.time() - start, 1),
    }
