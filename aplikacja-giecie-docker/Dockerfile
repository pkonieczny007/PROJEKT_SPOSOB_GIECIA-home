# Aplikacja "SPOSÓB GIĘCIA" — wersja Docker (Ubuntu/x86_64).
# Kod 1:1 z folderem aplikacja/; układ /app/aplikacja + /app/tworzenie_bazy
# odtwarza strukturę repo, dzięki czemu moduł WGRAJ DO BAZY
# (core/wgrywanie.py -> tworzenie_bazy/buduj_baze.py) działa bez zmian.

FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# Zależności najpierw — lepszy cache warstw.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Kod aplikacji + narzędzie budowy bazy (zależność WGRAJ DO BAZY).
COPY aplikacja/ ./aplikacja/
COPY tworzenie_bazy/ ./tworzenie_bazy/

# Dane (baza/dane/uploads/wyniki) wjeżdżają wolumenami z ./data (docker-compose).

EXPOSE 5210

# Serwer produkcyjny (nie dev-server Flaska). --chdir, aby "app:app"
# wskazywało /app/aplikacja/app.py. Dłuższy timeout na duże wykazy.
CMD ["gunicorn", "--chdir", "/app/aplikacja", \
     "-b", "0.0.0.0:5210", "-w", "2", "--timeout", "180", \
     "app:app"]
