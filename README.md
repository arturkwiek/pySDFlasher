# pySDFlasher

Webowy program do nagrywania obrazow systemowych na karty SD.
Dziala na **Raspberry Pi** jako serwer headless — obsluga przez przegladarke internetowa.

> **Nowy użytkownik?** Zacznij od [User Guide](USER_GUIDE.md) — znajdziesz tam instrukcję krok po kroku.

---

## Funkcje

- Wykrywanie podlaczonych dyskow USB — wylacznie bezpieczne nosniki (`TRAN=usb`, `RM=1`)
- Obsluga formatow: `.img`, `.img.xz`, `.zip` (zawierajacy `.img`)
- Postep nagrywania w czasie rzeczywistym (Server-Sent Events)
- Automatyczne odmontowanie partycji przed zapisem
- Ochrona przed path traversal i przypadkowym nadpisaniem dysku systemowego

## Wymagania

- Raspberry Pi z systemem Raspberry Pi OS (lub inna dystrybucja Debian/Ubuntu)
- Python 3.11+
- Narzedzia systemowe: `dd`, `lsblk`, `umount`, `sync`, `xz-utils`, `unzip`

## Szybki start

### 1. Klonowanie repozytorium

```bash
git clone https://github.com/yourname/pySDFlasher.git
cd pySDFlasher
```

### 2. Instalacja (jednym poleceniem)

```bash
sudo chmod +x install.sh
sudo ./install.sh
```

Skrypt automatycznie:
- zainstaluje zaleznosci systemowe
- utworzy srodowisko wirtualne Python w `.venv/`
- skonfiguruje i uruchomi usluge systemd `sd-writer`

### 3. Otworz w przegladarce

```
http://<IP_RASPBERRY_PI>:8080
```

---

## Reczna instalacja

```bash
sudo apt update
sudo apt install -y python3-venv util-linux xz-utils unzip

sudo mkdir -p /srv/images

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

sudo .venv/bin/uvicorn app:app --host 0.0.0.0 --port 8080
```

---

## Dodawanie obrazow

Skopiuj pliki do katalogu `/srv/images`:

```bash
sudo cp ubuntu-24.04-server.img.xz /srv/images/
sudo cp raspios-bookworm.img        /srv/images/
```

---

## Uzytkowanie

1. Otworz `http://<IP>:8080` w przegladarce
2. Wybierz obraz z listy
3. Podlacz czytnik kart SD z karta
4. Kliknij **Odswiez** — czytnik pojawi sie na liscie urzadzen
5. Wybierz urzadzenie i kliknij **Nagraj karte SD**
6. Obserwuj postep — po zakonczeniu mozesz wyjac karte

---

## Bezpieczenstwo

| Zabezpieczenie | Opis |
|---|---|
| Filtr urzadzen | Akceptowane wylacznie dyski z `TRAN=usb` i `RM=1` — nigdy eMMC/wbudowana karta RPi |
| Walidacja sciezki | Obrazy sa rozwiazywane przez `Path.resolve()` — brak mozliwosci path traversal |
| Brak wejscia recznego | Urzadzenie wybierane z listy wykrytej przez `lsblk`, nie wpisywane recznie |

---

## Struktura projektu

```
pySDFlasher/
├── app.py              # Aplikacja FastAPI (endpointy, SSE)
├── disk_utils.py       # Wykrywanie i walidacja urzadzen blokowych
├── writer.py           # Logika zapisu z raportowaniem postepu
├── templates/
│   └── index.html      # Interfejs webowy (Jinja2)
├── static/
│   ├── style.css       # Style (ciemny motyw, bez zewnetrznych CDN)
│   └── app.js          # Logika frontendu (SSE, odswiez dyski)
├── requirements.txt    # Zaleznosci Pythona
├── install.sh          # Skrypt instalacyjny
├── sd-writer.service   # Jednostka systemd
└── .gitignore
```

## API

| Endpoint | Metoda | Opis |
|---|---|---|
| `/` | GET | Strona glowna |
| `/api/disks` | GET | Lista bezpiecznych dyskow USB (JSON) |
| `/api/images` | GET | Lista dostepnych obrazow (JSON) |
| `/flash/stream` | GET | SSE: strumieniowanie postepu nagrywania |

---

## Zarzadzanie usluga

```bash
# Status
systemctl status sd-writer

# Zatrzymaj / uruchom
systemctl stop  sd-writer
systemctl start sd-writer

# Logi
journalctl -u sd-writer -f
```

---

## Konfiguracja

Domyslny katalog obrazow to `/srv/images`. Mozna zmienic w `app.py`:

```python
IMAGE_DIR = Path("/srv/images")
```

---

## Licencja

MIT

[Raspberry Pi Documentation — Getting started](https://www.raspberrypi.com/documentation/computers/getting-started.html)