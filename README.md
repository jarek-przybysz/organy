# Bardzo Ostry Dyżur (Organ ATTACK!) — Gra Online

Przeglądarkowa gra wieloosobowa (2–6 graczy) z polskim interfejsem i **oryginalnymi grafikami kart** wyodrębnionymi z pliku `WorkshopUpload` (110 pojedynczych plików JPG w folderze `static/cards/`).

- **24 karty Organów**: 23 standardowe (m.in. Serce, Mózg, Płuca, Kości, Nos, Mięśnie szkieletowe, Skóra, Wyrostek robaczkowy, Pęcherzyk żółciowy) + **Dziki Organ** (rozdawane po równo, nadmiarowe trafiają do pudełka).
- **102 karty Akcji i Ataku (84 unikalne ilustracje)**:
  - **55 Schorzeń** (min. 3 na każdy organ, w tym karty **USUŃ** takie jak *Miłość!*, *Pęknięty wyrostek!*, *Kolektomia całkowita!*, *Zapalenie trzustki!*),
  - **9 nazwanych Dzikich Chorób** (*Nowotwór!*, *Błąd Lekarski!*, *Hipochondria!*, *Infekcja!* i inne), **Epidemia!** (3×), **Martwica!** (4×), **Przerzuty!** (2×) oraz **Zaraźliwy!** (3×),
  - **Obrona i Leczenie**: **Wzmocnienie Odporności!** (5×), **Szczepionka!** (3× — przez 2 tury niewrażliwość na karty Schorzeń, Dzikie i Martwicę), **Kriokonserwacja!** (1× — przez 2 tury brak ruchów i całkowita niewrażliwość na każdy ruch rywali, w tym Przeszczep i Zaraźliwego), **Lekarstwo!** (2×) i **Cud Medycyny!** (1×),
  - **Taktyczne, Biurokracja i Pułapki**: **Przeszczep!** (zabranie organu przeciwnika wraz z dolegliwościami, bez oddawania swojego), **To Żyje!** (wskrzeszenie odrzuconego organu), **Uśpienie!**, **Narkolepsja!**, **Odwrócenie Trzewi!** (*Situs Inversus!*), **Przeziębienie!**, **Kontrola Kliniczna!**, **Badania!** (wybór karty z odrzuconych), **Pomylone Karty!** (przetasowanie stosu odrzuconych i rozdanie z niego po 5 kart przy zachowaniu reszty stosu odrzuconych), **Zgodnie z Przepisami!** oraz **Zatrucie!** (*POISONED!*).
- **Dwa tryby gry (+ Własny w poczekalni)**:
  - **Gra Normalna**: 2 schorzenia usuwają organ (4 na Dziki Organ), 1 ruch na turę (lub wymiana 1–2 kart), dobieranie do 5 kart, karty Natychmiastowe 🔥 poza turą.
  - **Gra Zaawansowana**: 3 schorzenia usuwają organ (5 na Dziki Organ), bez kart Dzikich, obowiązek zagrania wszystkich grywalnych kart tury, dobieranie po opróżnieniu ręki.

## Grafiki kart (`static/cards/`)

Wszystkie 110 kart (24 organy `organ_*.jpg`, 84 unikalne karty akcji/ataku oraz 2 rewersy `back_organ.jpg` i `back_attack.jpg`) znajduje się w folderze `static/cards/`. Aby ponownie pobrać i pociąć arkusze z `WorkshopUpload`, uruchom:
```bash
py extract_cards.py
```

## Jak uruchomić

### 1. Gra lokalna / w sieci Wi-Fi (LAN)
- **Windows**: kliknij dwukrotnie `start_local.bat` lub wpisz w terminalu:
  ```powershell
  py server.py
  ```
- **macOS / Linux**:
  ```bash
  python3 server.py
  ```
Otwórz w przeglądarce `http://localhost:8000`, utwórz pokój i wyślij znajomym link LAN (`http://192.168.x.x:8000/r/KOD`) widoczny w poczekalni.

### 2. Gra przez Internet (WWW)
- **Windows**: kliknij dwukrotnie `share_online.bat` (lub uruchom `.\share_online.bat` w PowerShell/CMD).
- **macOS / Linux**: uruchom `./share_online.sh`.

Skrypt automatycznie uruchomi serwer (jeśli jeszcze nie działa) i otworzy publiczny tunel `https://...` (przez `cloudflared`, `ngrok` lub `ssh` + `localhost.run`).
