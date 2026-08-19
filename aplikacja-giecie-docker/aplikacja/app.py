# -*- coding: utf-8 -*-
"""
Aplikacja Flask "SPOSÓB GIĘCIA".

Przyjmuje wykaz materiałowy (Excel .xlsx/.xlsm), przepuszcza go przez pipeline
wykrywania sposobu gięcia i zwraca KOPIĘ wykazu wzbogaconą o propozycje wraz
z raportem analizy. Oryginalny plik pozostaje nietknięty.
"""

import re
import time
from datetime import datetime
from pathlib import Path

from flask import (
    Flask,
    render_template,
    request,
    send_from_directory,
)

import config
from core.baza import znajdz_pliki_bazy
from core.pipeline import przetworz_wykaz
from core.podpowiedzi import znajdz_pliki_bazy as znajdz_pliki_bazy_komentarzy
from core.wgrywanie import wgraj_do_bazy
from core.wgrywanie_komentarzy import wgraj_do_bazy_komentarzy


# --- Inicjalizacja aplikacji ------------------------------------------------

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = config.MAX_CONTENT_LENGTH

# Utworzenie folderów roboczych przy starcie.
config.FOLDER_UPLOAD.mkdir(exist_ok=True)
config.FOLDER_WYNIKI.mkdir(exist_ok=True)
# Foldery na backupy plików baz (podfoldery katalogów baz nie są czytane).
if config.KATALOG_BAZY.is_dir():
    config.FOLDER_BACKUPY.mkdir(exist_ok=True)
if config.KATALOG_BAZY_KOMENTARZY.is_dir():
    config.FOLDER_BACKUPY_KOMENTARZY.mkdir(exist_ok=True)


# --- Funkcje pomocnicze -----------------------------------------------------

# Znaki niedozwolone w nazwach plików Windows: < > : " / \ | ? *
_ZNAKI_NIEDOZWOLONE = re.compile(r'[<>:"/\\|?*]')


def oczysc_nazwe(nazwa: str) -> str:
    """
    Oczyszcza nazwę pliku wyłącznie ze znaków niedozwolonych w Windows.

    Celowo NIE używamy werkzeug.secure_filename, ponieważ wycina ono polskie
    znaki i spacje. Zachowujemy polskie znaki i spacje, usuwamy tylko znaki,
    których system plików Windows nie akceptuje.
    """
    nazwa = _ZNAKI_NIEDOZWOLONE.sub("_", nazwa)
    # Usuwamy znaki kontrolne oraz obcinamy białe znaki i kropki z krańców.
    nazwa = "".join(z for z in nazwa if ord(z) >= 32).strip().strip(".")
    return nazwa or "wykaz"


def rozszerzenie_dozwolone(nazwa: str) -> bool:
    """Sprawdza, czy rozszerzenie pliku znajduje się na liście dozwolonych."""
    return Path(nazwa).suffix.lower() in config.DOZWOLONE_ROZSZERZENIA


def unikalna_sciezka_wyniku(stem: str, rozszerzenie: str) -> Path:
    """
    Buduje ścieżkę pliku wynikowego w FOLDER_WYNIKI.

    Wzorzec nazwy: <stem>_SPOSOB_GIECIA<rozszerzenie>. Jeśli plik już istnieje,
    dodaje przyrostek _2, _3, ... aż do znalezienia wolnej nazwy.
    """
    baza = f"{stem}_SPOSOB_GIECIA"
    kandydat = config.FOLDER_WYNIKI / f"{baza}{rozszerzenie}"
    licznik = 2
    while kandydat.exists():
        kandydat = config.FOLDER_WYNIKI / f"{baza}_{licznik}{rozszerzenie}"
        licznik += 1
    return kandydat


# --- Trasy ------------------------------------------------------------------

def przyjmij_upload(zadanie):
    """Wspólna walidacja i zapis przesłanego pliku (analiza i wgrywanie).

    Zwraca (sciezka_wejsciowa, oryginalna_nazwa, None) albo
    (None, None, (odpowiedz_bledu, kod_http)).
    """
    plik = zadanie.files.get("plik")

    if plik is None or not plik.filename:
        blad = render_template(
            "blad.html",
            komunikat="Nie wybrano żadnego pliku.",
        ), 400
        return None, None, blad

    if not rozszerzenie_dozwolone(plik.filename):
        blad = render_template(
            "blad.html",
            komunikat=(
                "Niedozwolone rozszerzenie pliku. "
                f"Dozwolone są wyłącznie: {', '.join(sorted(config.DOZWOLONE_ROZSZERZENIA))}."
            ),
        ), 400
        return None, None, blad

    # Oczyszczona oryginalna nazwa (z zachowaniem polskich znaków);
    # zapis pod nazwą ze znacznikiem czasu.
    oryginalna_nazwa = oczysc_nazwe(Path(plik.filename).name)
    znacznik = datetime.now().strftime("%Y%m%d_%H%M%S")
    sciezka_wejsciowa = config.FOLDER_UPLOAD / f"{znacznik}_{oryginalna_nazwa}"
    plik.save(str(sciezka_wejsciowa))
    return sciezka_wejsciowa, oryginalna_nazwa, None


@app.route("/", methods=["GET"])
def strona_glowna():
    """Formularz przesyłania wykazu wraz z informacją o bazach."""
    pliki_bazy = znajdz_pliki_bazy(config.KATALOG_BAZY)
    pliki_bazy_komentarzy = znajdz_pliki_bazy_komentarzy(config.KATALOG_BAZY_KOMENTARZY)
    kontekst = {
        "dozwolone": sorted(config.DOZWOLONE_ROZSZERZENIA),
        "katalog_bazy": str(config.KATALOG_BAZY),
        "katalog_bazy_komentarzy": str(config.KATALOG_BAZY_KOMENTARZY),
        "pliki_bazy": [p.name for p in pliki_bazy],
        "pliki_bazy_komentarzy": [p.name for p in pliki_bazy_komentarzy],
        "sciezka_elementy": str(config.SCIEZKA_ELEMENTY),
        "elementy_istnieje": config.SCIEZKA_ELEMENTY.exists(),
    }
    return render_template("index.html", **kontekst)


@app.route("/analiza", methods=["POST"])
def analiza():
    """Waliduje przesłany plik, uruchamia pipeline i zwraca raport."""
    sciezka_wejsciowa, oryginalna_nazwa, blad = przyjmij_upload(request)
    if blad:
        return blad

    oryginalna_sciezka = Path(oryginalna_nazwa)
    stem = oryginalna_sciezka.stem
    rozszerzenie = oryginalna_sciezka.suffix.lower()

    # Ścieżka pliku wynikowego (unikalna).
    sciezka_wynikowa = unikalna_sciezka_wyniku(stem, rozszerzenie)

    # Uruchomienie pipeline (baza z katalogu wskazanego w config,
    # spójnie z modułem WGRAJ DO BAZY). Wyjątki -> strona błędu.
    try:
        raport = przetworz_wykaz(
            sciezka_wejsciowa, sciezka_wynikowa,
            sciezka_bazy=config.KATALOG_BAZY,
            sciezka_bazy_komentarzy=config.KATALOG_BAZY_KOMENTARZY)
    except Exception as wyjatek:  # noqa: BLE001 - komunikat pokazujemy użytkownikowi
        return render_template(
            "blad.html",
            komunikat=f"Błąd podczas przetwarzania wykazu: {wyjatek}",
        ), 500

    return render_template(
        "wynik.html",
        raport=raport,
        nazwa_pobrania=sciezka_wynikowa.name,
    )


@app.route("/wgraj-do-bazy", methods=["POST"])
def wgranie_do_bazy():
    """MODUŁ WGRAJ DO BAZY: buduje plik bazy z przesłanego pliku wsadowego.

    Wynik ląduje w katalogu bazy jako baza_sposobu_giecia_wgranie_<DDMMRRRR>
    i od tej chwili jest widziany przez analizę (przeszukiwanie katalogu).
    """
    sciezka_wejsciowa, oryginalna_nazwa, blad = przyjmij_upload(request)
    if blad:
        return blad

    try:
        raport = wgraj_do_bazy(sciezka_wejsciowa, config.KATALOG_BAZY,
                               nazwa_zrodla=oryginalna_nazwa)
    except Exception as wyjatek:  # noqa: BLE001 - komunikat pokazujemy użytkownikowi
        return render_template(
            "blad.html",
            komunikat=f"Błąd podczas wgrywania do bazy: {wyjatek}",
        ), 500

    return render_template("wgranie.html", raport=raport)


@app.route("/wgraj-do-bazy-komentarzy", methods=["POST"])
def wgranie_do_bazy_komentarzy():
    """MODUŁ WGRAJ DO BAZY PODPOWIEDZI (KOMENTARZ / INFO / KOOP).

    Wynik ląduje w katalogu bazy jako baza_komentarzy_wgranie_<DDMMRRRR>
    i od tej chwili jest widziany przez analizę.
    """
    sciezka_wejsciowa, oryginalna_nazwa, blad = przyjmij_upload(request)
    if blad:
        return blad

    try:
        raport = wgraj_do_bazy_komentarzy(sciezka_wejsciowa,
                                          config.KATALOG_BAZY_KOMENTARZY,
                                          nazwa_zrodla=oryginalna_nazwa)
    except Exception as wyjatek:  # noqa: BLE001 - komunikat pokazujemy użytkownikowi
        return render_template(
            "blad.html",
            komunikat=f"Błąd podczas wgrywania do bazy podpowiedzi: {wyjatek}",
        ), 500

    return render_template("wgranie_komentarzy.html", raport=raport)


@app.route("/pobierz/<path:nazwa>", methods=["GET"])
def pobierz(nazwa: str):
    """Zwraca gotowy plik wynikowy z folderu wyników jako załącznik."""
    return send_from_directory(config.FOLDER_WYNIKI, nazwa, as_attachment=True)


@app.route("/pobierz-baze/<path:nazwa>", methods=["GET"])
def pobierz_baze(nazwa: str):
    """Zwraca plik bazy sposobu gięcia jako załącznik (do wglądu)."""
    return send_from_directory(config.KATALOG_BAZY, nazwa, as_attachment=True)


@app.route("/pobierz-baze-komentarzy/<path:nazwa>", methods=["GET"])
def pobierz_baze_komentarzy(nazwa: str):
    """Zwraca plik bazy podpowiedzi (osobny katalog niż baza gięcia)."""
    return send_from_directory(config.KATALOG_BAZY_KOMENTARZY, nazwa,
                               as_attachment=True)


# --- Start serwera ----------------------------------------------------------

if __name__ == "__main__":
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)
