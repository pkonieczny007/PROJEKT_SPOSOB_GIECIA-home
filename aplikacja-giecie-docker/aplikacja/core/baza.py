# -*- coding: utf-8 -*-
"""Krok 5-6 mechaniki: wartości z bazy sposobu gięcia + statusy.

Klucz dopasowania do bazy: (Nazwa, Material_Zlozenia) — tak zbudowane są
pliki w tworzenie_bazy/. Baza może składać się z WIELU plików w jednym
katalogu: czytane są wyłącznie pliki z wierzchu katalogu (bez podfolderów —
tam żyją backupy), których nazwa zaczyna się od "baza_sposobu_giecia"
(np. baza_sposobu_giecia.xlsx, baza_sposobu_giecia_v2.xlsx,
baza_sposobu_giecia_wgranie_10072026.xlsx). Backup dostaje przedrostek
"backup_" i ląduje w podfolderze backupy/, więc nigdy nie zostanie wczytany.

Sposób gięcia bywał wpisywany niejednolicie (LUSTRO, lustro, lustrzane
odbicie, LEWY, lewy, "1 x lutro"...), dlatego kod P/L/PL jest normalizowany.
"""
from pathlib import Path

import pandas as pd

from .wykaz import tekst
from .zakupy import czy_blacha

PREFIKS_BAZY = "baza_sposobu_giecia"

_cache_bazy = {}


def normalizuj_kierunek(wartosc):
    """'4 x lustro'/'lewy'/'lustrzane odbicie' -> L, 'jak pokazano'/'prawy' -> P,
    obie strony naraz (przypadek PL) -> PL. Łapie też literówki z list
    ('lutro', 'xlustro', 'pokaznao', 'lujstrzane odbicie', 'poa+kazano')."""
    t = tekst(wartosc).upper()
    if not t:
        return ""
    if t in ("P", "L"):
        return t
    if t in ("PL", "LP", "P+L", "L+P"):
        return "PL"
    lewo = any(s in t for s in ("LUSTR", "LUTR", "LEW", "ODBICIE"))
    prawo = any(s in t for s in ("POKAZ", "KAZANO", "PRAW"))
    if lewo and prawo:
        return "PL"
    if lewo:
        return "L"
    if prawo:
        return "P"
    return ""


def _liczba(wartosc):
    """Ilość jako liczba (float) albo None. Przyjmuje 4 / 4.0 / '4' / '4,0'."""
    t = tekst(wartosc).replace(",", ".")
    if not t:
        return None
    try:
        return float(t)
    except ValueError:
        return None


def _liczba_txt(x):
    """4.0 -> '4', 1.5 -> '1.5' (bez zbędnych zer)."""
    return str(int(x)) if x == int(x) else f"{x:g}"


def opis_giecia(kod, ilosc):
    """Buduje tekst 'sposób gięcia' z kodu P/L/PL i BIEŻĄCEJ ilości (float/None):
      P  -> '<ilosc> x jak pokazano'
      L  -> '<ilosc> x lustrzane odbicie'
      PL -> '<ilosc/2> x jak pokazano, <ilosc/2> x lustrzane odbicie'
    Gdy ilość nieznana — wersja bez liczby."""
    jak = "jak pokazano"
    lustro = "lustrzane odbicie"
    if kod == "P":
        return f"{_liczba_txt(ilosc)} x {jak}" if ilosc is not None else jak
    if kod == "L":
        return f"{_liczba_txt(ilosc)} x {lustro}" if ilosc is not None else lustro
    if kod == "PL":
        if ilosc is not None:
            polowa = _liczba_txt(ilosc / 2)
            return f"{polowa} x {jak}, {polowa} x {lustro}"
        return f"{jak}, {lustro}"
    return ""


def _ilosc_wiersza(ws, r, kol_anz, kol_ilosc):
    """Ilość dla wiersza: ILOŚĆ DO WYKONANIA (jeśli kolumna jest i ma wartość),
    w innym razie Anz."""
    if kol_ilosc:
        v = _liczba(ws.cell(r, kol_ilosc).value)
        if v is not None:
            return v
    if kol_anz:
        return _liczba(ws.cell(r, kol_anz).value)
    return None


def znajdz_pliki_bazy(katalog):
    """Pliki bazy z wierzchu katalogu (BEZ podfolderów — tam są backupy):
    nazwa zaczyna się od PREFIKS_BAZY, rozszerzenie .xlsx/.xlsm.
    Posortowane od najnowszego (mtime) — przy zdublowanym kluczu
    (Nazwa, Material_Zlozenia) wygrywa wpis z najświeższego pliku."""
    katalog = Path(katalog)
    if not katalog.is_dir():
        return []
    pliki = [p for p in katalog.iterdir()
             if p.is_file()
             and p.name.startswith(PREFIKS_BAZY)
             and p.suffix.lower() in (".xlsx", ".xlsm")]
    return sorted(pliki, key=lambda p: (-p.stat().st_mtime, p.name))


def _wczytaj_plik_bazy(sciezka):
    """Wpisy z jednego pliku bazy (pierwsza karta); pierwszy wpis wygrywa."""
    sciezka = Path(sciezka)
    df = pd.read_excel(sciezka, dtype=str).fillna("")
    for kol in ("Nazwa", "Material_Zlozenia"):
        if kol not in df.columns:
            raise ValueError(f"Baza {sciezka.name} nie zawiera kolumny '{kol}'")
    kol_opis = next((k for k in df.columns
                     if k.strip().lower() in ("sposób gięcia", "sposob giecia")), None)
    kol_kod = next((k for k in df.columns
                    if k.strip().lower() == "baza_sposobu_giecia"), None)
    baza = {}
    for _, wiersz in df.iterrows():
        klucz = (tekst(wiersz["Nazwa"]), tekst(wiersz["Material_Zlozenia"]))
        if not klucz[0] or klucz in baza:
            continue
        opis = tekst(wiersz[kol_opis]) if kol_opis else ""
        kod = tekst(wiersz[kol_kod]).upper() if kol_kod else ""
        if kod not in ("P", "L", "PL"):
            kod = normalizuj_kierunek(kod) or normalizuj_kierunek(opis)
        baza[klucz] = (opis, kod)
    return baza


def wczytaj_bazy(sciezki):
    """Scalona baza z wielu plików (w podanej kolejności — pierwszy wygrywa):
    {(Nazwa, Material_Zlozenia): (opis sposobu gięcia, kod P/L/PL)};
    cache po zestawie (ścieżka, mtime)."""
    sciezki = [Path(s) for s in sciezki]
    klucz_cache = tuple((str(s), s.stat().st_mtime) for s in sciezki)
    if klucz_cache not in _cache_bazy:
        _cache_bazy.clear()
        baza = {}
        for sciezka in sciezki:
            for klucz, wartosc in _wczytaj_plik_bazy(sciezka).items():
                baza.setdefault(klucz, wartosc)
        _cache_bazy[klucz_cache] = baza
    return _cache_bazy[klucz_cache]


def wczytaj_baze(sciezka):
    """Baza z pojedynczego pliku ALBO z katalogu (wszystkie pliki bazy wg
    znajdz_pliki_bazy, najnowszy plik wygrywa przy zdublowanym kluczu)."""
    sciezka = Path(sciezka)
    if sciezka.is_dir():
        return wczytaj_bazy(znajdz_pliki_bazy(sciezka))
    return wczytaj_bazy([sciezka])


def zastosuj_baze(ws, wiersz_naglowka, baza, kol_zakupy, kol_nazwa, kol_mz,
                  kol_propozycja, kol_technologia, kol_pl,
                  kol_sposob, kol_z_bazy, kol_kod, kol_status, kol_uwagi,
                  kol_anz=None, kol_ilosc=None, pl_wielopozycyjne=None):
    """Dla wierszy BLACHA nadaje sposób gięcia i status.

    Kolumny wynikowe:
    - kol_z_bazy  : opis "sposób gięcia" WPROST z bazy (stare ilości, referencja)
    - kol_sposob  : "sposób gięcia" PRZELICZONY z kodu P/L/PL + bieżąca ilość
                    (ILOŚĆ DO WYKONANIA jeśli jest, inaczej Anz.)
    - kol_kod     : kod P/L/PL (DODATKOWA KOLUMNA)

    Priorytet źródeł kierunku:
    1. baza (klucz Nazwa + Material_Zlozenia)      -> SPRAWDZONE (baza)
    2. rysunek wielopozycyjny: P/L z propozycji    -> SPRAWDZONE (propozycja P/L)
       (pl_wielopozycyjne = {wiersz: 'P'/'L'} z modułu prawe_lewe)
    3. reszta: P/L lub technologia gięcia (G*)     -> DO SPRAWDZENIA (rysunek)
    """
    pl_wielopozycyjne = pl_wielopozycyjne or {}
    z_bazy = do_sprawdzenia = brak_propozycji = z_propozycji_pl = 0
    for r in range(wiersz_naglowka + 1, ws.max_row + 1):
        if not czy_blacha(ws.cell(r, kol_zakupy).value):
            continue
        nazwa = tekst(ws.cell(r, kol_nazwa).value)
        material_zlozenia = tekst(ws.cell(r, kol_mz).value)
        trafienie = baza.get((nazwa, material_zlozenia)) if nazwa else None
        kod_propozycji = pl_wielopozycyjne.get(r, "")

        if trafienie:
            opis, kod = trafienie
            if opis:
                ws.cell(r, kol_z_bazy).value = opis      # opis z bazy (referencja)
            if kod:
                ws.cell(r, kol_kod).value = kod
                sposob = opis_giecia(kod, _ilosc_wiersza(ws, r, kol_anz, kol_ilosc))
                if sposob:
                    ws.cell(r, kol_sposob).value = sposob  # przeliczony na bieżącą ilość
            if kod and kod_propozycji and kod != kod_propozycji:
                ws.cell(r, kol_uwagi).value = (f"KONFLIKT: baza={kod}, "
                                               f"propozycja={kod_propozycji} — sprawdzić rysunek")
            ws.cell(r, kol_status).value = "SPRAWDZONE (baza)"
            z_bazy += 1
            continue

        if kod_propozycji:
            # rysunek wielopozycyjny — pozycja (pX) określa stronę,
            # więc P/L z propozycji wyznacza kierunek bez oglądania rysunku
            ws.cell(r, kol_kod).value = kod_propozycji
            sposob = opis_giecia(kod_propozycji, _ilosc_wiersza(ws, r, kol_anz, kol_ilosc))
            if sposob:
                ws.cell(r, kol_sposob).value = sposob
            ws.cell(r, kol_status).value = "SPRAWDZONE (propozycja P/L)"
            ws.cell(r, kol_uwagi).value = ("kierunek z pozycji propozycji "
                                           "(rysunek wielopozycyjny)")
            z_propozycji_pl += 1
            continue

        if not tekst(ws.cell(r, kol_propozycja).value):
            ws.cell(r, kol_status).value = "BRAK PROPOZYCJI"
            brak_propozycji += 1
            continue

        technologia = tekst(ws.cell(r, kol_technologia).value).upper()
        pl = tekst(ws.cell(r, kol_pl).value)
        if pl or technologia.startswith("G"):
            ws.cell(r, kol_status).value = "DO SPRAWDZENIA (rysunek)"
            do_sprawdzenia += 1

    return {"z_bazy": z_bazy, "do_sprawdzenia": do_sprawdzenia,
            "brak_propozycji": brak_propozycji,
            "z_propozycji_pl": z_propozycji_pl}
