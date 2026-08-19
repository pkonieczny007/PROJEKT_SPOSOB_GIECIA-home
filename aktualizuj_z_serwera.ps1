# Pobiera na Windows najnowszą wersję z GitHuba (zmiany zrobione na serwerze).
#
# Aktualizuje OBIE kopie: roboczą na C: i tę na QNAP. Każda kopia ma własne
# repozytorium git i pobiera zmiany SAMA — dlatego NIE wolno ich synchronizować
# robocopy wraz z katalogiem .git. Właśnie to raz doprowadziło do rozjazdu
# historii (dwa commity z tego samego rodzica i odbity push).
#
# Użycie:
#   powershell -ExecutionPolicy Bypass -File aktualizuj_z_serwera.ps1
#
# Skrypt niczego nie nadpisuje na siłę: gdy w kopii są niezapisane zmiany,
# przerywa i mówi, co zrobić.

$kopie = @(
    @{ nazwa = "robocza (C:)"; sciezka = "C:\Python_CLaude\PROJEKT_SPOSOB_GIECIA-home" },
    @{ nazwa = "QNAP";         sciezka = "\\QNAP-ENERGO\Projekty_INTEGRA\PLANOWANIE\AKTUALNE_PROJEKTY\PROJEKT_SPOSOB_GIECIA_full\PROJEKT_SPOSOB_GIECIA-home" }
)

$bledy = 0
foreach ($k in $kopie) {
    $p = $k.sciezka
    Write-Host "`n=== $($k.nazwa) ===" -ForegroundColor Cyan
    if (-not (Test-Path $p)) {
        Write-Host "  BRAK katalogu: $p" -ForegroundColor Red
        $bledy++
        continue
    }

    $galaz = git -C $p branch --show-current
    Write-Host "  gałąź: $galaz"

    # --ignore-submodules: podmoduł tmp/PROJEKT-SPRAWDZANIE-W-BAZIE potrafi
    # wysypać status na udziale sieciowym, a do aktualizacji jest nieistotny.
    $zmiany = git -C $p status --porcelain --ignore-submodules
    if ($zmiany) {
        Write-Host "  NIEZAPISANE ZMIANY ($(($zmiany | Measure-Object).Count)) — pomijam tę kopię." -ForegroundColor Yellow
        $zmiany | Select-Object -First 10 | ForEach-Object { Write-Host "    $_" }
        Write-Host "  Zapisz je (git add -A; git commit) albo odrzuć (git checkout -- .), potem uruchom ponownie." -ForegroundColor Yellow
        $bledy++
        continue
    }

    git -C $p fetch origin 2>&1 | Out-Null
    $przed = git -C $p rev-parse --short HEAD
    # --ff-only: jeśli lokalnie powstał commit, pull ma się NIE udać zamiast
    # tworzyć merge po cichu. Wtedy trzeba to rozwiązać ręcznie.
    $wynik = git -C $p pull --ff-only 2>&1 | Out-String
    $po = git -C $p rev-parse --short HEAD

    if ($LASTEXITCODE -ne 0) {
        Write-Host "  PULL NIE PRZESZEDŁ — kopia ma własne commity albo rozjazd." -ForegroundColor Red
        Write-Host $wynik
        Write-Host "  Rozwiąż ręcznie (git log --oneline --graph --all), nie używaj force." -ForegroundColor Red
        $bledy++
        continue
    }

    if ($przed -eq $po) {
        Write-Host "  bez zmian ($po)" -ForegroundColor Green
    } else {
        Write-Host "  zaktualizowano: $przed -> $po" -ForegroundColor Green
        git -C $p log --oneline "$przed..$po" | ForEach-Object { Write-Host "    $_" }
    }
}

Write-Host ""
if ($bledy -eq 0) {
    Write-Host "Gotowe — obie kopie aktualne." -ForegroundColor Green
} else {
    Write-Host "Zakończono z $bledy problemem/problemami — patrz wyżej." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "UWAGA: bazy (.xlsx) na QNAP w katalogach baza_giecia / baza_komentarzy"
Write-Host "to dane produkcyjne — git ich nie aktualizuje i tak ma zostać."
