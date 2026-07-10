# Reguły wykrywania ZŁOŻEŃ w liście materiałowej

Dotyczy list materiałowych (SAP, pierwsza zakładka pliku, np. `WYKAZ`).
**Złożenie** = pozycja nadrzędna, która składa się z podpozycji (ma "dzieci"
w strukturze BOM). Wykryte złożenia dostają wpis **`ZŁOŻENIE`** w kolumnie
**`ZAKUPY`**.

## Używane kolumny

| Kolumna | Znaczenie | Przykład |
|---|---|---|
| `Stufe` | poziom zagnieżdżenia w strukturze (liczba kropek + numer) | `.1`, `..2`, `...3`, `....4` |
| `Zeinr` | numer rysunku / dokumentu pozycji | `51730549`, `SL10250284` |
| `ZEF` | atrybut rysunku — wypełniony zwykle tylko przy złożeniach | `1`, `3`, `4` |
| `ZEV` | atrybut rysunku — j.w. | `B`, `C` |
| `ZAKUPY` | kolumna docelowa klasyfikacji (tu wpisujemy `ZŁOŻENIE`) | |

---

## Skrypt 1: `zlozenia_pogrubienie.py` — reguła POGRUBIENIA

> Wiersz jest złożeniem, gdy komórka w kolumnie `Zeinr` jest **niepusta
> i pogrubiona** (bold).

Opiera się na ręcznym formatowaniu pliku przez klienta/technologa — działa
tylko wtedy, gdy pogrubienia są konsekwentnie naniesione.

## Skrypt 2: `zlozenia_stufe.py` — reguły STRUKTURALNE (Stufe / Zeinr / ZEF / ZEV)

Wiersz jest złożeniem, gdy spełnia **przynajmniej jedną** z reguł:

| Reguła | Opis |
|---|---|
| **R1 — pierwszy Zeinr** | Pierwszy od góry wiersz z niepustym `Zeinr` to złożenie główne (cała maszyna/urządzenie, poziom `.1`). |
| **R2 — ZEF/ZEV** | Jakakolwiek wartość w `ZEF` **albo** `ZEV` → złożenie. |
| **R3 — dzieci wg Stufe** | Pozycja ma podpozycje: następny wiersz z niepustym `Stufe` ma **głębszy poziom** (np. po `..2` następuje `...3`). Łapie złożenia, które **nie mają** wartości w ZEF/ZEV ("czasami nie ma wartości"). |

R3 jest regułą "ratunkową" dla R2 — w pliku testowym istnieją złożenia bez
ZEF/ZEV (np. `SPRITZBLECH SPG`, `HYDRAULIK SEITENAUSTRAGSBAND`,
`INST.MAT.*FOERDERBAND*`), które wykrywa tylko struktura Stufe.

## Skrypt 3: `zlozenia_stufe_blacha.py` — ZŁOŻENIA + BLACHY

Wykrywa złożenia dokładnie jak skrypt 2 (R1+R2+R3), a **dodatkowo**:

> Wiersz, który NIE jest złożeniem, dostaje **`BLACHA`**, gdy wartość
> w pierwszej kolumnie o nagłówku zaczynającym się od `Bezeichnung`
> zaczyna się od **`BLECH`** (np. `BLECH*015,00*1.0577+N*S355J2+N`).

Uwagi:
- nagłówek `Bezeichnung` bywa dopełniony kropkami
  (`Bezeichnung.........`) — dlatego dopasowanie "zaczyna się od",
- porównanie bez rozróżniania wielkości liter,
- pierwszeństwo ma `ZŁOŻENIE` — wiersz oznaczony jako złożenie nie jest
  już sprawdzany pod kątem blachy,
- na pliku testowym: **78/78** wierszy zgodnych ze starą klasyfikacją
  `ZAKUPY_OLD = BLACHA`, zero fałszywych trafień (w pliku nie było np.
  pozycji typu `BLECHSCHRAUBE`, która też zaczyna się od BLECH — gdyby
  się trafiła w innych plikach, zostałaby błędnie oznaczona; kandydat
  na doprecyzowanie reguły, np. wymóg `BLECH*`).

---

## Wyniki na pliku testowym `test45677205_lista_materiałowa`

Porównanie ze starą, ręczną klasyfikacją `ZAKUPY_OLD` (66 wierszy `ZŁOŻENIE`
na 5405 wierszy danych):

| Metoda | Wpisanych `ZŁOŻENIE` | Nadmiar vs stara klasyfikacja | Pominięte |
|---|---|---|---|
| Skrypt 1 — pogrubienie | 67 | w2, w36, w51 | **w255, w273** |
| Skrypt 2 — Stufe/ZEF/ZEV | 69 | w2, w36, w51 | — (wykrył wszystkie 66) |
| Skrypt 3 — jak skrypt 2 + BLACHA | 69 + 78 `BLACHA` | j.w.; BLACHA: zgodność 78/78 | — |

## Znane przypadki graniczne (do świadomej decyzji człowieka)

1. **w2 — złożenie główne** (`FOERDERBAND BB500X...`, Stufe `.1`): stara
   klasyfikacja miała `sbm`, nowa reguła R1 celowo wpisuje `ZŁOŻENIE`
   ("pierwszy od góry nr Zeinr to złożenie").
2. **w36 — `ROHR` (SL10250284)**: pozycja kupowana (stara klasyfikacja
   `PROFILE`), ale ma podwiersze materiałowe (surowa rura `ST-R GSW*033,7...`
   + nakrętka), więc R3 widzi "dzieci"; jest też pogrubiona i ma `ZEF=3`,
   więc obie metody oznaczą ją jako `ZŁOŻENIE`.
3. **w51 — `HYDRAULIKZYLINDER` (SL10250503)**: pozycja kupowana (stara
   klasyfikacja `sbm`), bez dzieci, ale ma `ZEF=3` i pogrubienie — obie
   metody oznaczą ją jako `ZŁOŻENIE`.

   → Wniosek: pozycje z numerami `SL...` bywają **kupowane w całości** mimo
   cech złożenia; jeśli to problem, kandydat na przyszłą regułę-wyjątek.
4. **w255, w273 — złożenia bez pogrubienia**: stara klasyfikacja `ZŁOŻENIE`,
   ale `Zeinr` nie jest pogrubiony i brak ZEF/ZEV — skrypt 1 ich **nie
   wykryje**, skrypt 2 wykrywa przez R3 (mają dzieci wg Stufe).

**Rekomendacja:** skrypt 2 (strukturalny) jest pewniejszy — nie zależy od
ręcznego formatowania i wykrył 66/66 starych złożeń. Skrypt 1 traktować
jako szybką alternatywę, gdy plik ma zadbane pogrubienia.

---

## Obsługa skryptów (wspólna)

1. Skopiuj/odpal skrypt **w folderze z plikami Excel** — pokaże numerowaną
   listę plików `.xlsx`/`.xlsm` (pomija pliki tymczasowe `~$` i wcześniejsze
   wyniki `_ZLOZENIA_`).
2. Wybierz plik numerem; można też podać od razu argumentem:
   `python zlozenia_stufe.py "plik.xlsx"` albo `python zlozenia_stufe.py 3`.
3. Skrypt przetwarza **pierwszą zakładkę**; nagłówka szuka w pierwszych
   30 wierszach; gdy nie ma kolumny `ZAKUPY`, dodaje ją na końcu tabeli.
4. Wynik zapisywany jest jako **kopia** obok oryginału
   (`<nazwa>_ZLOZENIA_POGRUBIENIE.<roz>` / `<nazwa>_ZLOZENIA_STUFE.<roz>`) —
   **oryginał zostaje nietknięty**; makra `.xlsm` są zachowywane.
5. Wymagania: Python 3 + `openpyxl` (`pip install openpyxl`).
