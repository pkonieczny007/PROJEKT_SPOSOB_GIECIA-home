#!/usr/bin/env bash
# Instalator aplikacji SPOSÓB GIĘCIA na serwerze Ubuntu (Docker).
# Uruchom z katalogu projektu:  sudo ./install_ubuntu.sh
set -euo pipefail

# Zawsze pracuj w katalogu skryptu (przenośność).
cd "$(dirname "$0")"

# --- 1. Wymagany root ------------------------------------------------------
if [ "$(id -u)" -ne 0 ]; then
  echo "Ten skrypt wymaga uprawnień root. Uruchom: sudo ./install_ubuntu.sh"
  exit 1
fi

# --- 2. Docker (instaluj tylko gdy brak) -----------------------------------
if ! command -v docker >/dev/null 2>&1; then
  echo "Docker nie jest zainstalowany — instaluję (get.docker.com)..."
  curl -fsSL https://get.docker.com | sh
else
  echo "Docker już zainstalowany."
fi

# Compose v2 (wtyczka 'docker compose').
if ! docker compose version >/dev/null 2>&1; then
  echo "BŁĄD: brak 'docker compose' (v2). Zainstaluj docker-compose-plugin."
  exit 1
fi

# --- 2b. cifs-utils (wymagany do montażu udziału QNAP po CIFS) --------------
if ! dpkg -s cifs-utils >/dev/null 2>&1; then
  echo "Instaluję cifs-utils (montaż QNAP)..."
  apt-get update -qq && apt-get install -y cifs-utils
else
  echo "cifs-utils już zainstalowany."
fi

# --- 3. Plik .env ----------------------------------------------------------
# Uwaga: QNAP/Samba potrafi ukrywać pliki z kropką — sprawdź 'ls -la',
# jeśli .env.example "nie istnieje".
if [ ! -f .env ]; then
  if [ -f .env.example ]; then
    cp .env.example .env
    # installer działa jako root — oddaj .env użytkownikowi, żeby dało się
    # go edytować bez sudo (inaczej 'nano .env' nie zapisze zmian).
    if [ -n "${SUDO_USER:-}" ]; then
      chown "${SUDO_USER}:$(id -gn "${SUDO_USER}")" .env 2>/dev/null || true
    fi
    echo "Utworzono .env z .env.example."
    echo ">>> Uzupełnij w .env dane logowania QNAP (QNAP_USERNAME/QNAP_PASSWORD) i uruchom ponownie."
    echo "    (edytuj:  nano .env )"
    exit 0
  else
    echo "BŁĄD: brak .env oraz .env.example (sprawdź 'ls -la' — pliki z kropką bywają ukryte)."
    exit 1
  fi
fi

# Nie startuj z niewypełnionymi poświadczeniami QNAP.
# Pomijamy KOMENTARZE (linie z '#') — inaczej wzmianka o TU_WPISZ w nagłówku
# .env dawałaby fałszywy alarm mimo wpisanych danych.
if grep -v '^[[:space:]]*#' .env | grep -q "TU_WPISZ"; then
  echo "BŁĄD: w .env są niewypełnione pola TU_WPISZ_* (dane logowania QNAP)."
  echo "      Uzupełnij QNAP_USERNAME i QNAP_PASSWORD, potem uruchom ponownie."
  exit 1
fi

# --- 4. Budowa i start -----------------------------------------------------
echo "Buduję i uruchamiam kontener..."
docker compose up -d --build

# --- 5. Adres --------------------------------------------------------------
PORT="$(grep -E '^PORT=' .env | cut -d= -f2 | tr -d '[:space:]')"
PORT="${PORT:-5210}"
IP="$(hostname -I 2>/dev/null | awk '{print $1}')"
echo ""
echo "Gotowe. Aplikacja SPOSÓB GIĘCIA działa:"
echo "  http://${IP:-<IP-serwera>}:${PORT}"
echo ""
echo "Podgląd logów:   docker compose logs -f giecie"
echo "Zatrzymanie:     docker compose down"
