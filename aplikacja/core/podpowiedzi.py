# -*- coding: utf-8 -*-
"""Podpowiedzi dla kolumn KOMENTARZ / INFO / KOOP — druga baza aplikacji.

Analogia do bazy sposobu gięcia (core/baza.py), ale:
- klucz to SAMA `Nazwa` (Zeinr_pPosn) — bez Material_Zlozenia. Komentarz
  „wypalić z ocynku" czy INFO „tokarz" to cecha SAMEGO elementu, nie jego
  kontekstu w złożeniu (sprawdzone na danych: dodanie kontekstu tylko
  rozdrabnia klucze i obniża pokrycie);
- dotyczy WSZYSTKICH wierszy z Zeinr, nie tylko blach (INFO „tokarz" siedzi
  na pozycjach toczonych, KOOP na profilach i złącznych).

Pliki bazy leżą w tym samym katalogu co baza sposobu gięcia, ale mają własny
prefiks `baza_komentarzy` — dzięki temu obie bazy nie widzą siebie nawzajem
(core/baza.py szuka `baza_sposobu_giecia*`).

Kanonizacja i filtr szumu poniżej NIE są wymyślone — wynikają z pomiaru na
110 wykazach (walidacja hold-out: baza z 2025 sprawdzana na wykazach 2026).
Wskaźnik „zgodności" = jak często ten sam element w INNYM zamówieniu dostaje
tę samą wartość.
"""
import re
from pathlib import Path

import pandas as pd

from .wykaz import tekst

PREFIKS_BAZY = "baza_komentarzy"

# Pola bazy i ich kolumny wynikowe w wykazie.
POLA = ("KOMENTARZ", "INFO", "KOOP")

KOLUMNY_WYNIKOWE = {
    "KOMENTARZ": "propozycja komentarze dla technologów",
    "INFO": "propozycja INFO",
    "KOOP": "propozycja KOOP/USŁUGA",
}
KOLUMNA_UWAG = "propozycja_uwagi"

# Nagłówki bazy (jeden wiersz = jeden klucz Nazwa).
NAGLOWKI_BAZY = [
    "wykaz", "Zeinr", "Posn", "Nazwa", "ZAKUPY",
    "KOMENTARZ", "KOMENTARZ_wykazow", "KOMENTARZ_warianty",
    "INFO", "INFO_wykazow", "INFO_warianty",
    "KOOP_USLUGA", "KOOP_wykazow", "KOOP_warianty",
    "FLAGA_USUWANA",
]
# nazwa kolumny bazy trzymającej wartość danego pola
KOLUMNA_BAZY = {"KOMENTARZ": "KOMENTARZ", "INFO": "INFO", "KOOP": "KOOP_USLUGA"}
PRZEDROSTEK_BAZY = {"KOMENTARZ": "KOMENTARZ", "INFO": "INFO", "KOOP": "KOOP"}

_cache_bazy = {}


# --- normalizacja tekstu -----------------------------------------------------

_OGONKI = str.maketrans("ąćęłńóśźż", "acelnoszz")


def _bez_ogonkow(t: str) -> str:
    return t.translate(_OGONKI)


def _znorm(wartosc) -> str:
    """Wartość do porównań: lower, bez zdublowanych spacji, bez krańcowych."""
    return re.sub(r"\s+", " ", tekst(wartosc).lower()).strip()


def _naglowek_znorm(wartosc) -> str:
    return _bez_ogonkow(_znorm(wartosc))


def klucz_wartosci(wartosc) -> str:
    """Wartość sprowadzona do postaci porównawczej (lower, bez zdublowanych spacji).

    Technolodzy zapisują to samo raz małymi, raz wielkimi literami
    („kooperacja"/„KOOPERACJA", „STALMET"/„stalmet"). Przy zliczaniu to MUSI
    być jedna wartość — inaczej sztucznie rozbijamy większość i podpowiadamy
    raz taki, raz inny zapis.
    """
    return _znorm(wartosc)


# --- rozpoznanie kolumn źródłowych w wykazie ---------------------------------

def dopasuj_pole(naglowek) -> str:
    """Nazwa nagłówka -> pole bazy (KOMENTARZ/INFO/KOOP) albo "".

    UWAGA: w 82 ze 110 wykazów nagłówek komentarza ma literówkę
    („KOMENTARZE DLA TECHONLOOW"), obok wariantów „Komentarz dla technologów"
    i „Komentarze dla technologów" — stąd dopasowanie po fragmentach.
    """
    n = _naglowek_znorm(naglowek)
    if not n:
        return ""
    # Nasze własne kolumny wynikowe nie są źródłem danych — bez tego
    # „propozycja KOOP/USŁUGA" pasowałaby do reguły KOOP, a ponowne wgranie
    # przerobionego wykazu wciągałoby do bazy jej własne podpowiedzi.
    if n.startswith("propozycja"):
        return ""
    if "koment" in n and ("techno" in n or "techon" in n):
        return "KOMENTARZ"
    if n == "info":
        return "INFO"
    if "koop" in n:
        return "KOOP"
    return ""


def znajdz_kolumny_zrodlowe(ws, wiersz_naglowka) -> dict:
    """{pole: nr kolumny} dla kolumn KOMENTARZ/INFO/KOOP w wykazie.

    Przy powtórzonym nagłówku wygrywa pierwsza (najniższy indeks) kolumna.
    """
    znalezione = {}
    for c in range(1, ws.max_column + 1):
        pole = dopasuj_pole(ws.cell(wiersz_naglowka, c).value)
        if pole and pole not in znalezione:
            znalezione[pole] = c
    return znalezione


# --- szum: czego NIE wolno przenosić między zleceniami -----------------------

# Treści zależne od konkretnego zamówienia — zmierzona zgodność 0%.
SZUM_WZORCE = (
    # MAGAZYN — decyzja technologa, NIE cecha elementu. W danych historycznych
    # wygląda na spójny (92% zgodności), ale to złudzenie: mówi tylko, że
    # ostatnim razem pozycja była brana z magazynu. Dostępność sprawdza się
    # KAŻDORAZOWO, więc podpowiadanie tego wprowadzałoby w błąd.
    # Reguła biznesowa od technologów — NIE przywracać na podstawie statystyki.
    r"magazyn",
    r"ral\s*\d",                    # kolory RAL (0/76 zgodności)
    r"\d+\s*szt",                   # ilości sztuk
    r"korekt",
    r"blad|bledn",                  # "błąd wymiarowania", "błąd ilości"
    r"popraw",
    r"zmian",
    r"powieksz",
    r"dodan|dodatkow",
    r"do zakupu",
    r"do wyjasnien",
    r"wysylk",
    r"termin",
    r"z innego zlecenia",
    r"\brev\.",                     # „Rev. A" — numer rewizji zlecenia, nie usługa
)
_SZUM_RE = re.compile("|".join(SZUM_WZORCE))

# Wartości bezwzględnie zależne od zlecenia — mierzone osobno DLA KAŻDEGO POLA,
# bo to samo słowo bywa wiedzą w jednym polu, a szumem w drugim:
# „aggregate" w KOOP ma 98% zgodności, a w KOMENTARZU tylko 1%.
SZUM_DOKLADNE = {
    "KOMENTARZ": {"aggregate", "koop", "kooperacja?"},
    "INFO": {"sworznie", "gięcie", "kooperacja"},
    "KOOP": {"ocynk", "tak"},        # „ocynk" w KOOP: 0/2966 zgodności
}

# „usunięte" / „pozycja usunięta" — 100% zgodności, ale to NIE jest komentarz
# technologiczny, tylko sygnał „ta pozycja bywała wyrzucana ze zlecenia".
# Nie podpowiadamy jej w kolumnie komentarza, tylko ustawiamy flagę.
_USUNIETE_RE = re.compile(r"usuni|uzuni")


def czy_usuniete(wartosc) -> bool:
    """Czy wartość to sygnał 'pozycja usunięta' (obsługuje literówkę 'uzunięta')."""
    return bool(_USUNIETE_RE.search(_bez_ogonkow(_znorm(wartosc))))


def czy_szum(pole, wartosc) -> bool:
    """Czy wartość jest decyzją jednorazową dla zlecenia (nie przenosimy jej).

    Sprawdzane na SUROWEJ wartości, przed kanonizacją — inaczej „kooperacja?"
    (25% zgodności) zostałaby po obcięciu znaku zapytania uznana za
    „kooperacja" (93% zgodności), czyli szum przebrałby się za wiedzę.
    """
    w = _znorm(wartosc)
    if not w:
        return True
    if w in SZUM_DOKLADNE.get(pole, ()):
        return True
    return bool(_SZUM_RE.search(_bez_ogonkow(w)))


# --- kanonizacja: sprowadzenie wariantów słownych do jednej postaci ----------

# Zawsze wybieramy BRZMIENIE DOMINUJĄCE w danych — niczego nie wymyślamy.
# Zysk zmierzony: precyzja INFO 63.2% -> 78.0%, KOMENTARZ 92.6% -> 95.2%.
KANON = {
    "KOMENTARZ": {
        "wypalić z ocynku": "wypalić z bl. ocynkowanej",
        "palić z ocynku": "wypalić z bl. ocynkowanej",
        "wypalić z blachy ocynkowanej": "wypalić z bl. ocynkowanej",
        "palić z bl. ocynkowanej": "wypalić z bl. ocynkowanej",
        "palić z blachy ocynkowanej": "wypalić z bl. ocynkowanej",
        "wyalić z ocynku": "wypalić z bl. ocynkowanej",
        "program na otwory": "program do palenia otworów",
        "pozycja uzunięta": "pozycja usunięta",
    },
    "INFO": {
        "bębny": "bęben",
        "tokarz?": "tokarz",            # zgodność „tokarz?" z „tokarz": 96%
        "główki do siłownika": "główka do siłownika",
        "hb": "hb/hardox",
    },
    "KOOP": {},
}
# Celowo NIE scalamy „map" i „bęben" — to różne treści na tych samych
# wierszach (667 par sprzecznych). Rozstrzyga je częstość, a wariant
# alternatywny trafia do kolumny uwag, żeby technolog widział wątpliwość.


def kanonizuj(pole, wartosc) -> str:
    """Wariant słowny -> postać dominująca. Nieznane wartości bez zmian."""
    w = _znorm(wartosc)
    kanon = KANON.get(pole, {}).get(w)
    return kanon if kanon else tekst(wartosc)


def przygotuj_wartosc(pole, wartosc):
    """Surowa komórka -> (wartość do bazy, czy_flaga_usuwana).

    Zwraca ("", True) dla „usunięte", ("", False) dla szumu i pustych.
    """
    if not tekst(wartosc):
        return "", False
    if czy_usuniete(wartosc):
        return "", True
    if czy_szum(pole, wartosc):
        return "", False
    return kanonizuj(pole, wartosc), False


# --- odczyt bazy -------------------------------------------------------------

def znajdz_pliki_bazy(katalog):
    """Pliki bazy podpowiedzi z wierzchu katalogu (bez podfolderów — backupy).

    Sortowane od najnowszego (mtime): przy tym samym kluczu i polu wygrywa
    wpis z najświeższego pliku (ta sama zasada co w bazie sposobu gięcia).
    """
    katalog = Path(katalog)
    if not katalog.is_dir():
        return []
    pliki = [p for p in katalog.iterdir()
             if p.is_file()
             and p.name.startswith(PREFIKS_BAZY)
             and p.suffix.lower() in (".xlsx", ".xlsm")]
    return sorted(pliki, key=lambda p: (-p.stat().st_mtime, p.name))


def _wczytaj_plik_bazy(sciezka):
    """Wpisy z jednego pliku bazy: {Nazwa: {pole: (wartosc, ile, warianty),
    "USUWANA": bool}}. Pierwszy wiersz z danym kluczem wygrywa."""
    sciezka = Path(sciezka)
    df = pd.read_excel(sciezka, dtype=str).fillna("")
    if "Nazwa" not in df.columns:
        raise ValueError(f"Baza {sciezka.name} nie zawiera kolumny 'Nazwa'")

    baza = {}
    for _, wiersz in df.iterrows():
        nazwa = tekst(wiersz["Nazwa"])
        if not nazwa or nazwa in baza:
            continue
        wpis = {}
        for pole in POLA:
            kol = KOLUMNA_BAZY[pole]
            wartosc = tekst(wiersz[kol]) if kol in df.columns else ""
            if not wartosc:
                continue
            kol_ile = f"{PRZEDROSTEK_BAZY[pole]}_wykazow"
            kol_war = f"{PRZEDROSTEK_BAZY[pole]}_warianty"
            ile = tekst(wiersz[kol_ile]) if kol_ile in df.columns else ""
            warianty = tekst(wiersz[kol_war]) if kol_war in df.columns else ""
            wpis[pole] = (wartosc, ile, warianty)
        flaga = tekst(wiersz["FLAGA_USUWANA"]).upper() if "FLAGA_USUWANA" in df.columns else ""
        wpis["USUWANA"] = flaga in ("TAK", "TRUE", "1", "X")
        if wpis.get("USUWANA") or any(p in wpis for p in POLA):
            baza[nazwa] = wpis
    return baza


def wczytaj_bazy(sciezki):
    """Scalona baza z wielu plików (w podanej kolejności — pierwszy wygrywa).

    Scalanie idzie PER POLE, nie per cały klucz: jeżeli świeże wgranie ma dla
    elementu tylko INFO, a duża baza ma dla niego komentarz — zostają oba.
    Flaga „pozycja usuwana" sumuje się (wystarczy jedno wystąpienie).
    Cache po zestawie (ścieżka, mtime).
    """
    sciezki = [Path(s) for s in sciezki]
    klucz_cache = tuple((str(s), s.stat().st_mtime) for s in sciezki)
    if klucz_cache not in _cache_bazy:
        _cache_bazy.clear()
        baza = {}
        for sciezka in sciezki:
            for nazwa, wpis in _wczytaj_plik_bazy(sciezka).items():
                cel = baza.setdefault(nazwa, {"USUWANA": False})
                for pole in POLA:
                    if pole in wpis and pole not in cel:
                        cel[pole] = wpis[pole]
                cel["USUWANA"] = cel["USUWANA"] or wpis.get("USUWANA", False)
        _cache_bazy[klucz_cache] = baza
    return _cache_bazy[klucz_cache]


def wczytaj_baze(sciezka):
    """Baza z pojedynczego pliku ALBO z katalogu (wszystkie pliki bazy)."""
    sciezka = Path(sciezka)
    if sciezka.is_dir():
        return wczytaj_bazy(znajdz_pliki_bazy(sciezka))
    return wczytaj_bazy([sciezka])


# --- zastosowanie podpowiedzi w wykazie --------------------------------------

def zastosuj_podpowiedzi(ws, wiersz_naglowka, baza, kol_zeinr, kol_posn,
                         kolumny_wynikowe, kol_uwagi, kolumny_zrodlowe=None):
    """Wypełnia kolumny „propozycja ..." dla wierszy z czytelnym Zeinr.

    Podpowiedź trafia do OSOBNYCH kolumn — nigdy nie nadpisujemy tego, co
    technolog wpisał ręcznie. Kolumna uwag zbiera sygnały ostrzegawcze:
    warianty alternatywne, informację o pozycji bywającej usuwaną oraz
    rozbieżność z wpisem ręcznym.

    `kolumny_zrodlowe` (opcjonalnie) — {pole: nr kolumny} oryginalnych kolumn
    technologa; służy wyłącznie do zgłoszenia rozbieżności w uwagach.
    """
    kolumny_zrodlowe = kolumny_zrodlowe or {}
    trafienia = {pole: 0 for pole in POLA}
    wierszy_z_podpowiedzia = bez_trafienia = flagi = rozbieznosci = 0

    for r in range(wiersz_naglowka + 1, ws.max_row + 1):
        zeinr = tekst(ws.cell(r, kol_zeinr).value)
        if not zeinr or zeinr.startswith("="):
            continue
        posn = tekst(ws.cell(r, kol_posn).value) if kol_posn else ""
        wpis = baza.get(f"{zeinr}_p{posn}")
        if not wpis:
            bez_trafienia += 1
            continue

        uwagi = []
        cos_wpisano = False
        for pole in POLA:
            dane = wpis.get(pole)
            if not dane:
                continue
            wartosc, ile, warianty = dane
            ws.cell(r, kolumny_wynikowe[pole]).value = wartosc
            trafienia[pole] += 1
            cos_wpisano = True
            if warianty:
                uwagi.append(f"{pole}: także {warianty}")
            kol_zrodlowa = kolumny_zrodlowe.get(pole)
            if kol_zrodlowa:
                recznie = tekst(ws.cell(r, kol_zrodlowa).value)
                # Rozbieżność zgłaszamy TYLKO dla wartości porównywalnych.
                # Treści jednorazowe (MAGAZYN, kolory RAL, korekty ilości) nie
                # są sprzeczne z podpowiedzią — mówią o czym innym, więc
                # wołanie o nich to szum. Kanonizacja przy okazji wycisza
                # różnice czysto zapisowe („KOOPERACJA" vs „kooperacja").
                porownywalne, _ = przygotuj_wartosc(pole, recznie)
                if porownywalne and _znorm(porownywalne) != _znorm(wartosc):
                    uwagi.append(f'{pole}: w wykazie wpisano „{recznie}”')
                    rozbieznosci += 1

        if wpis.get("USUWANA"):
            uwagi.append("w poprzednich zamówieniach pozycja bywała usuwana")
            flagi += 1
            cos_wpisano = True

        if uwagi:
            ws.cell(r, kol_uwagi).value = "; ".join(uwagi)
        if cos_wpisano:
            wierszy_z_podpowiedzia += 1

    return {
        "wierszy_z_podpowiedzia": wierszy_z_podpowiedzia,
        "komentarz": trafienia["KOMENTARZ"],
        "info": trafienia["INFO"],
        "koop": trafienia["KOOP"],
        "flagi_usuwana": flagi,
        "rozbieznosci": rozbieznosci,
        "bez_trafienia": bez_trafienia,
    }
