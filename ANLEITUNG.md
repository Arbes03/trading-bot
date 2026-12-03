# Demo-Trading-Bot (Spielgeld)

Ein Bot, der 48 Werte beobachtet (alle DAX-Aktien und 8 große Index-ETFs) und mit **10.000 € Spielgeld** automatisch kauft und verkauft.
Er ist kostenlos, braucht keine Anmeldung bei einem Broker und nutzt **kein echtes Geld**. Er ist keine Anlageberatung.

Es gibt zwei Arten, ihn laufen zu lassen:

| | Auf deinem PC | Bei GitHub (Cloud) |
|---|---|---|
| Läuft, wenn der PC aus ist | nein | **ja** |
| Webseite | `http://localhost:8050` (nur dieser PC) | `https://DEINNAME.github.io/trading-bot/` (überall, auch Handy) |
| Bedienen (Start/Stopp, Backtest, Motor wechseln) | ja, auf der Webseite | nur zuschauen; Änderungen über Dateien bei GitHub |

---

## A) Auf deinem PC

| Datei (Doppelklick) | Was sie macht |
|---|---|
| `START` | Startet Bot und Webseite und öffnet die Seite im Browser (oder öffnet nur die Seite, wenn der Bot schon läuft) |
| `autostart_einschalten` | Bot und Webseite starten nach jedem Hochfahren automatisch, unsichtbar im Hintergrund |
| `autostart_ausschalten` | Schaltet den Autostart wieder aus |

- Beenden: auf der Webseite unter *Strategie & Einstellungen* → **Bot & Webseite beenden**
- Was passiert ist, steht in `bot.log`
- Der PC darf nicht in den Energiesparmodus gehen (*Einstellungen → System → Energie*)

## B) Bei GitHub, damit der Bot läuft, wenn der PC aus ist

GitHub führt den Bot **alle 15 Minuten** aus (Mo–Fr während der Börsenzeit) und veröffentlicht die Webseite.
Kosten: 0 €. Du brauchst nur ein kostenloses GitHub-Konto.

1. **Konto anlegen:** auf [github.com](https://github.com) auf *Sign up* klicken (kostenlos).
2. **Neues Projekt anlegen:** oben rechts **+** → *New repository*
   - Name: `trading-bot`
   - Sichtbarkeit: **Public**. Nur dann ist die Webseite kostenlos. Sichtbar ist dann der Code und das Spielgeld-Depot, keine persönlichen Daten. Dein GitHub-Benutzername steht aber in der Adresse.
   - Sonst nichts ankreuzen → *Create repository*
3. **Hochladen:** Gib Claude die Adresse des Projekts (z. B. `https://github.com/DEINNAME/trading-bot`). Claude lädt alles hoch. Dabei öffnet sich einmal ein Browserfenster, in dem du dich bei GitHub anmeldest.
4. **Webseite einschalten:** im Projekt bei GitHub *Settings* → *Pages* → bei *Source* **GitHub Actions** auswählen.
5. **Ersten Lauf starten:** Reiter *Actions* → falls gefragt, Workflows erlauben → links **Trading-Bot (Spielgeld)** → **Run workflow**.
   Nach 1–2 Minuten ist die Webseite unter `https://DEINNAME.github.io/trading-bot/` erreichbar.
6. **PC-Bot ausschalten:** Damit nicht zwei Bots mit zwei verschiedenen Depots handeln: Doppelklick auf `autostart_ausschalten` und auf der lokalen Webseite *Bot & Webseite beenden*.

**Bei GitHub etwas ändern** (im Projekt auf die Datei klicken → Stift-Symbol → *Commit changes*):
- Motor wechseln: Datei `motor.txt` → z. B. `turbo`, `vorsichtig` oder `schnell` hineinschreiben
- Von vorn anfangen: Dateien `trades.csv`, `verlauf.csv`, `protokoll.json` löschen und in `depot.json` den Inhalt durch `{"bargeld": 10000.0, "positionen": {}}` ersetzen

Gut zu wissen: GitHub startet geplante Läufe oft stark verspätet (teils nur alle 6–10 Stunden). Deshalb startet jeder Lauf nach etwa 10 Minuten Pause den nächsten selbst, so prüft der Bot etwa alle 15 Minuten. Der Zeitplan springt nur ein, falls diese Kette einmal abreißt.

**So bleibt der Bot zuverlässig:**
- Jeder Lauf startet nach etwa 10 Minuten den nächsten selbst; der Zeitplan springt ein, falls diese Kette abreißt.
- Hakt ein Teil einer Runde (Marktübersicht, Stimme, eine Nachricht, die Webseite), läuft der Rest trotzdem; was gehakt hat, steht in `benachrichtigung.json` unter `letzte_teilfehler`.
- Hat GitHub den Bot länger als 3 Stunden nicht gestartet, schreibt er dir in Telegram „Ich war eine Weile weg“, sobald er wieder läuft.
- Jeden Morgen kommt der Morgengruß. Kommt bis 12 Uhr keiner, lief der Bot den ganzen Morgen nicht.

### Live-Vergleich (Schatten-Depots)

Im Menü **Live-Vergleich**: Jeder Motor (Vorsichtig, Offensiv, Turbo, Schnell) handelt in der Cloud live mit einem eigenen,
unsichtbaren 500-€-Spielgeld-Depot mit, mit denselben Kursen und Gebühren, aber ohne Notbremse. Dazu ein Depot, das am Start
einfach den MSCI World kauft und liegen lässt. Die Rangliste und der Verlauf zeigen, welcher Motor in der Wirklichkeit am
meisten bringt. Aussagekräftig erst nach 2–3 Wochen. Die Schatten-Depots schicken keine Nachrichten und liegen im Ordner
`schatten/` (zum Neustart des Vergleichs den Ordner bei GitHub löschen).

### Automatische Motorwahl

Jeden Montag (erste Runde der Woche) schaut der Bot in den Live-Vergleich: Hat ein anderer Motor in den letzten 14 Tagen
mindestens 2 Prozentpunkte mehr verdient als der aktuelle und liegt im Plus, wechselt der echte Bot auf ihn und schickt
dir eine Telegram-Nachricht mit der Rangliste. So fährt der Bot immer mit dem Motor, der gerade in der Wirklichkeit am
besten läuft. Ausschalten: `AUTO_MOTORWAHL = False` in `config.py`. Die ersten Entscheidungen sind möglich, sobald die
Schatten-Depots 14 Tage laufen (ab 14.12.2026). Ein Wechsel kostet Gebühren, deshalb der Mindest-Vorsprung.

**Zurzeit ausgeschaltet:** Im Rückblick-Test über fast 3 Jahre hätte die Montags-Wahl weniger gebracht als einfach immer
Turbo (bestenfalls −6 % statt −2 %), weil sie nach Glückssträhnen auf schwächere Motoren wechselt. Der Live-Vergleich
läuft weiter; zeigt er über Wochen klar einen besseren Motor, wird die Wahl wieder eingeschaltet.

### Radar-Motor (alles)

Ein weiteres Schatten-Depot im Live-Vergleich: Der Radar-Motor sucht in allen 70 Werten plus 41 weiteren (22 große
US-Aktien, 11 Branchen-ETFs wie Halbleiter, Rüstung, Uran, Gold, Silber, Platin und 5 gehebelte ETFs) den Wert, der
in ca. 3 Tagen mindestens 4 % gestiegen ist **und** gute Nachrichten hat, und verkauft bei deutlich schlechten
Nachrichten. Er läuft nur als Schatten-Depot, der echte Bot handelt weiter nur die 70 Werte. Die Zusatzwerte stehen in
`config.py` unter `RADAR_WERTE`. Achtung: Im Rückblick-Test machten mehr Werte Turbo eher schlechter, und gehebelte
ETFs sind sehr riskant; der Live-Vergleich zeigt, ob die Nachrichten das ändern.

### Keine Käufe kurz vor Quartalszahlen (Finnhub)

Vor Quartalszahlen springen Aktien über Nacht oft stark. Der Bot kauft deshalb keine Aktie, deren Zahlen in den nächsten
2 Tagen kommen (`KEINE_KAEUFE_VOR_ZAHLEN_TAGE` in `config.py`). Die Termine kommen von **finnhub.io** (kostenloser Zugang).
Einrichten (einmalig, ca. 3 Minuten):
1. Auf https://finnhub.io/register ein kostenloses Konto anlegen (E-Mail bestätigen).
2. Im Finnhub-Dashboard den **API Key** kopieren.
3. Bei GitHub im Projekt: *Settings → Secrets and variables → Actions → New repository secret*,
   Name `FINNHUB_KEY`, als Wert den Schlüssel einfügen, *Add secret*.

Ab dem nächsten Lauf ist die Sperre aktiv. Ohne Schlüssel ist sie aus, der Bot läuft trotzdem normal.
Finnhub kennt vor allem US-Kürzel; für DAX-Werte nutzt der Bot die US-Zertifikate (ADR), Krypto und ETFs haben keine Sperre.

### News-Motoren (öffentliche Schlagzeilen)

Zwei zusätzliche Motoren lesen vor dem Kauf die Schlagzeilen der letzten 2 Tage zu einem Wert und bewerten sie einfach als
positiv oder negativ. Quellen (öffentlich, kostenlos): Google News (Handelsblatt, WELT, onvista, finanzen.net ...),
Yahoo Finance News (Reuters, Barron's, Seeking Alpha ...) und Yahoos Liste „gerade im Trend“ (Trend + gute Nachrichten = +1):
- **Turbo + News:** wie Turbo, kauft aber nur bei eher positiven Schlagzeilen und verkauft sofort bei deutlich schlechten.
- **News-Rakete:** steigt schon ab +3 % statt +5 % ein, aber nur bei klar positiven Schlagzeilen.

Beide laufen als Schatten-Depots im Live-Vergleich mit. Wenn einer nach 2–3 Wochen klar vorne liegt, kann er der echte Motor
werden (`motor.txt` → `turbo_news` oder `news_rakete`). Es zählen nur öffentlich erschienene Nachrichten: Handeln mit
geleakten, nicht öffentlichen Informationen wäre Insiderhandel und ist verboten. Im Rückblick-Test wirken die News-Regeln
nicht (es gibt keine alten Schlagzeilen).

### „Wie läuft's?“ – der Bot erzählt dir die Lage

Im Menü direkt neben **Übersicht** auf **Wie läuft's?** tippen (oder oben auf den Titel **Demo-Trading-Bot**): Der Bot erzählt mit einer echten, menschlich klingenden Stimme, wie das Depot steht, was er hält, wann er verkauft, welcher Wert einem Kauf am nächsten ist und wie viel Luft bis zur Notbremse bleibt. Der gerade gesprochene Satz wird hervorgehoben; auf einen Satz tippen springt dorthin, der runde Knopf stoppt.

Der Bericht wird bei jeder Prüfrunde neu erstellt. Die Stimme ist die kostenlose Microsoft-Neural-Männerstimme „Florian“ (Paket `edge-tts`), einstellbar in `config.py` unter `LAGE_STIMME`. Klappt die Sprachdatei einmal nicht, liest die Webseite mit der Stimme deines Geräts vor; der Bot läuft in jedem Fall weiter.

### Gewinnkonto (gesicherte Gewinne)

Verkauft der Bot eine Aktie **mit Gewinn**, legt er den **Gewinn** auf das Gewinnkonto. Den eingesetzten Betrag
nutzt er weiter zum Handeln. Das Gewinnkonto wird **nie wieder investiert**; es ist das Geld, das man sich
auszahlen lassen würde. Verluste gehen vom Handelsgeld ab, das Gewinnkonto bleibt unangetastet.
Ausschalten: in `config.py` `GEWINNE_SICHERN = False`.

Wichtig: Weil Gewinne beiseitegelegt und Verluste vom Handelsgeld abgezogen werden, kann das **Handelsgeld mit der Zeit
schrumpfen**, auch wenn der Bot insgesamt im Plus ist. Im Backtest über 2 Jahre: insgesamt +8,2 % (statt +6,9 % ohne
Gewinnkonto) und weniger Rückgang (8,9 % statt 12,1 %), aber am Ende nur noch ca. 4.570 € Handelsgeld und 6.260 € gesichert.

### Notbremse

Fällt das Depot **5 % unter das Startkapital** (bei 500 € also unter 475 €), verkauft der Bot **alles** und **pausiert**:
Er kauft nichts mehr, bis du ihn freigibst. Du bekommst dazu eine Telegram-Nachricht, und die Webseite zeigt einen roten Hinweis.

**Freigeben:** In Telegram `/weiter` schreiben. Oder im GitHub-Projekt auf *Add file → Create new file*, Name `notbremse_aufheben.txt` (Inhalt egal), *Commit changes*.
Der Bot hebt die Pause beim nächsten Lauf auf und meldet sich in Telegram.

**Nach der Freigabe misst die Notbremse neu:** Sie greift dann 5 % unter dem Depotwert bei der Freigabe (z. B. 472,50 € → 448,87 €). Sonst würde sie sofort wieder auslösen, weil das Depot ja schon unter der alten Grenze liegt.
**Untergrenze:** Unter 85 % vom Startkapital (425 €) lässt sich der Bot nicht mehr freigeben, dann hilft nur noch das Zurücksetzen. So kann er nicht immer weiter verlieren.

Einstellen in `config.py`: `NOTBREMSE_AB` (Abstand, `None` = aus) und `NOTBREMSE_BODEN` (Untergrenze).

Im Backtest hätte die Notbremse den Verlust des schnellen Motors von −38 % auf −5 % begrenzt;
beim vorsichtigen Motor hat sie in den letzten 2 Jahren nie ausgelöst.

### Nachrichten aufs Handy (Telegram)

Der Bot schickt bei jedem Kauf und Verkauf eine Nachricht und jeden Handelstag nach Börsenschluss einen Tagesabschluss.

1. In Telegram bei **@BotFather** `/newbot` schreiben und einen Bot anlegen. Er schickt dir den **Token**.
2. Deinem neuen Bot einmal **Start** schreiben.
3. Deine **Chat-ID** holen (z. B. bei **@userinfobot**: Start tippen, er antwortet mit deiner Id).
4. Bei GitHub unter *Settings → Secrets and variables → Actions* zwei Geheimnisse anlegen:
   `TELEGRAM_TOKEN` (der Token) und `TELEGRAM_CHAT_ID` (die Id).

**Dem Bot Befehle schicken** (nur aus deinem eigenen Chat, andere werden ignoriert):

| Befehl | Was passiert |
|---|---|
| `/verkaufen` | Alle Aktien verkaufen und pausieren. Ist die Börse zu, passiert es bei der nächsten Öffnung. |
| `/weiter` | Pause aufheben (auch nach der Notbremse) bzw. angeforderten Verkauf abbrechen |
| `/stand` | Aktuellen Stand schicken |
| `/hilfe` | Befehle anzeigen |

Der Bot läuft täglich von etwa 7 bis 21 Uhr (auch am Wochenende) und liest deine Nachrichten bei jedem Lauf.
GitHub startet die Läufe oft verspätet, rechne mit 15–60 Minuten bis zur Antwort. Verkauft wird nur zur Börsenzeit.

**Automatische Nachrichten:** bei jedem Kauf und Verkauf, an Handelstagen um 12 Uhr ein Zwischenstand
(`ZWISCHENSTAND_UM` in `config.py`) und nach Börsenschluss ein Tagesabschluss.
**Jeden Morgen** (auch am Wochenende, ab 8 Uhr mit der ersten Prüfung) ein Morgengruß: „Ich laufe ✅“, Depotstand,
was der Bot hält und wann er verkauft, welcher Wert einem Kauf am nächsten ist, Abstand zur Notbremse und der Plan
für die Woche. Kommt bis 12 Uhr kein Morgengruß, lief der Bot den ganzen Morgen nicht (`MORGENGRUSS_AB` in `config.py`).

Beim nächsten Lauf kommt die Nachricht „Trading-Bot verbunden ✅“. Ob es klappt, steht auch in der Datei
`benachrichtigung.json` im Projekt (`eingerichtet` und ggf. `letzter_fehler`).
Token vergessen? Bei @BotFather `/mybots` → deinen Bot → **API Token**.

---

## Die Strategie-Motoren

| Motor | Wie er handelt |
|---|---|
| **Vorsichtig** (Standard) | Stundenkerzen, kauft nur in längeren Aufwärtstrends, darf über Nacht halten, höchstens 2 Käufe pro Tag, wenige Trades |
| **Offensiv (Momentum)** | Stundenkerzen, kauft die stärksten Aufsteiger der letzten ca. 5 Tage, bis zu 33 % pro Aktie, höchstens 3 Positionen, Stop-Loss −3 % |
| **Turbo (1 Rakete)** | Stundenkerzen, steckt ca. 70 % in den einen Wert, der in ca. 3 Tagen am stärksten gestiegen ist (mind. +5 %), Stop-Loss −5 %, Gewinnmitnahme +15 %. Sehr riskant |
| **Schnell (Daytrading)** | 5-Minuten-Kerzen, reagiert auf jede kleine Bewegung, verkauft abends alles, sehr viele Trades |

Nach einem Motorwechsel verkauft der Bot Positionen des alten Motors (zur Börsenzeit), sobald sie die Plätze des neuen Motors blockieren.

Alle Zahlen stehen in `config.py`. Nach Änderungen immer zuerst einen Backtest machen (lokale Webseite → *Backtest*).

Backtest-Ergebnisse (Stand 26.10.2026, ohne Steuern):

| Motor | Zeitraum | Bot | Einfach kaufen & halten | Größter Rückgang |
|---|---|---|---|---|
| Schnell | 60 Tage | −38,0 % | −1,2 % | 38,1 % |
| Vorsichtig | dieselben 60 Tage | −8,9 % | −1,2 % | 10,3 % |
| Offensiv | dieselben 60 Tage | −3,7 % | −1,2 % | 12,8 % |
| Vorsichtig | 2 Jahre | +5,7 % | +31,7 % | 12,4 % |
| Offensiv | 2 Jahre | +3,5 % | +31,7 % | 28,9 % |

**Getestete Verbesserungen (Nov. 2026, vorsichtiger Motor, 2 Jahre, ohne Notbremse):**
Gold dazu −1,5 %, + Gewinnschutz ab +3 % −5,2 %, + Tauschen der schwächsten Position −7,5 %,
Gewinnziel 5 % / 7 % −3,6 % / −7,6 %, gegenüber **+2,1 %** ohne diese Änderungen. Alle sind deshalb ausgeschaltet,
lassen sich aber in `config.py` einschalten (`ROHSTOFFE_HANDELN`, `gewinnschutz_ab`, `tauschen`).

Die Ergebnisse reagieren empfindlich auf kleine Änderungen (z. B. ein paar Tage anderer Zeitraum oder die
Reihenfolge, in der Käufe geprüft werden). Ein früherer Lauf ergab für „Vorsichtig“ über 2 Jahre noch +13,5 %.

Vergangene Ergebnisse garantieren nichts für die Zukunft.

## Dateien

| Datei | Inhalt |
|---|---|
| `config.py` | Alle Einstellungen: Werte, Kosten, Risiko, Motoren |
| `strategie.py` | Kauf- und Verkaufsregeln der Motoren |
| `depot.py` | Spielgeld-Konto und Trade-Protokoll |
| `handel.py` | Gemeinsame Handelslogik |
| `daten.py` | Kursabruf von Yahoo Finance (ca. 15 Minuten verzögert) |
| `bot.py` | Der Bot, der dauerhaft auf dem PC läuft |
| `backtest.py` | Test an vergangenen Kursen (`python backtest.py` vergleicht beide Motoren) |
| `webseite.py`, `web/index.html` | Die Webseite |
| `uebersicht.py` | Berechnet, was die Webseite anzeigt (PC und Cloud gleich) |
| `cloud_runde.py`, `.github/workflows/bot.yml` | Die Cloud-Version für GitHub |
| `depot.json`, `trades.csv`, `verlauf.csv` | Der gespeicherte Stand (zum Neustart löschen bzw. zurücksetzen) |
