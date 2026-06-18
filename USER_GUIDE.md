# pySDFlasher — User Guide

> Przewodnik dla użytkownika. Informacje dla deweloperów i opis API znajdziesz w [README.md](README.md).

---

## Pierwsze uruchomienie

Po instalacji i wejściu na `http://<IP>:8080` zobaczysz trzy sekcje:

| Element | Opis |
|---|---|
| **Obraz systemu** | Lista plików z `/srv/images` |
| **Urządzenie docelowe** | Wykryte dyski USB (tylko wymienne, `RM=1`) |
| **Przycisk ▶ Nagraj** | Aktywny dopiero gdy wybrane są obraz i urządzenie |

---

## Nagrywanie karty SD — krok po kroku

### 1. Dodaj obraz systemu

Skopiuj plik obrazu na Raspberry Pi do katalogu `/srv/images`:

```bash
# Z innego komputera przez scp:
scp ubuntu-24.04.img.xz pi@192.168.1.10:/srv/images/

# Lub bezpośrednio na RPi:
sudo cp ~/Downloads/raspios.img.xz /srv/images/
```

Odśwież stronę — obraz pojawi się na liście.

### 2. Podłącz czytnik kart SD

Włóż kartę SD do czytnika i podłącz go do portu USB Raspberry Pi.

> Karta musi być **odczytywalna przez czytnik zewnętrzny USB** — wbudowany slot microSD RPi jest zablokowany przez filtr bezpieczeństwa.

### 3. Wykryj urządzenie

Kliknij przycisk **↺ Odśwież** obok pola urządzenia. Czytnik pojawi się na liście w formacie:

```
/dev/sda — Generic USB Card Reader (14.9G)
```

### 4. Uruchom nagrywanie

Wybierz obraz i urządzenie, a następnie kliknij **▶ Nagraj kartę SD**.

Podczas nagrywania widoczny jest:
- pasek postępu z procentem i MB zapisanymi / łącznie
- dziennik zdarzeń (odmontowanie partycji, postęp `dd`, `sync`)

### 5. Zakończenie

Po pojawieniu się komunikatu **„Zapis zakończony pomyślnie!"** możesz bezpiecznie wyjąć kartę.  
Przycisk **← Nagraj kolejną kartę** resetuje interfejs do następnego nagrywania.

---

## Obsługiwane formaty obrazów

| Format | Opis | Polecenie zapisu |
|---|---|---|
| `.img` | Surowy obraz dysku | `dd if=obraz.img of=/dev/sdX` |
| `.img.xz` / `.xz` | Obraz skompresowany XZ | `xzcat obraz.img.xz \| dd of=/dev/sdX` |
| `.zip` | Archiwum zawierające `.img` | `unzip -p obraz.zip \| dd of=/dev/sdX` |

---

## Rozwiązywanie problemów

| Problem | Przyczyna | Rozwiązanie |
|---|---|---|
| Brak obrazów na liście | Pusty katalog `/srv/images` | Skopiuj plik `.img`/`.img.xz`/`.zip` do `/srv/images` |
| Brak urządzeń USB | Czytnik nie wykryty | Sprawdź połączenie USB; kliknij ↺ Odśwież |
| Urządzenie nie pojawia się | Dysk nie spełnia kryterium `RM=1` lub `TRAN=usb` | Użyj czytnika USB (nie hubu z zasilaniem) |
| Błąd dd (kod ≠ 0) | Zapis nieudany — uszkodzona karta lub błąd odczytu | Sprawdź logi w dzienniku; spróbuj z inną kartą |
| Strona niedostępna | Usługa nie działa | `sudo systemctl restart sd-writer` |

### Sprawdzenie logów usługi

```bash
journalctl -u sd-writer -n 50 --no-pager
```

### Ręczny test wykrywania dysków

```bash
lsblk -o NAME,TYPE,SIZE,MODEL,TRAN,RM
```

Szukaj wierszy z `TRAN=usb` i `RM=1`.
