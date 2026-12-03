"""Der Live-Bot: beobachtet die Kurse und handelt mit Spielgeld.

Normalerweise über die Webseite gestartet (webseite.py).
Ohne Webseite:  python bot.py      (beenden mit Strg+C)
"""

import threading
from contextlib import nullcontext
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import config
from daten import fuer_alle, kurse_laden
from depot import Depot, verlauf_eintragen
from handel import kaeufe_erlaubt, notbremse_pruefen, ticker_pruefen, uhrzeit, wunsch_verkauf_pruefen
from strategie import Motor, aktiver_motor, momentum_bedingung, reihenfolge

ZONE = ZoneInfo(config.ZEITZONE)
KANDIDATEN_ANZAHL = 5
letzte_kandidaten: list[dict] = []  # die Werte, die beim letzten Mal am nächsten an einem Kauf waren


def boerse_offen(jetzt: datetime) -> bool:
    return jetzt.weekday() < 5 and config.BOERSE_AUF <= uhrzeit(jetzt) < config.BOERSE_ZU


def runde(depot: Depot, motor: Motor, tagesstart: float, sperre=None, *, verlauf_datei: str | None = None,
          kandidaten_merken: bool = True) -> tuple[dict, list[str], int]:
    """Eine Prüfrunde: Kurse laden, handeln, speichern.

    Gibt (aktuelle Kurse, Meldungen, Anzahl Werte mit aktuellen Daten) zurück.
    """
    jetzt = datetime.now(ZONE)
    # Zur Xetra-Zeit alles, sonst nur Krypto. Gehaltene Werte immer laden, damit der Depotwert stimmt.
    werte = list(config.WATCHLIST) + (list(config.RADAR_WERTE) if motor.alle_werte else [])
    handelbar = [t for t in werte if boerse_offen(jetzt) or config.rund_um_die_uhr(t)]
    laden = list(dict.fromkeys(handelbar + list(depot.positionen) + [config.VERGLEICH_ETF]))
    geladen, fehler = fuer_alle(lambda t: kurse_laden(t, motor.zeitraum_live, motor), laden)
    meldungen = [f"Fehler beim Laden von {t}: {f}" for t, f in fehler.items()]
    # Feiertag oder Datenproblem: keine aktuellen Kurse, also nicht handeln
    max_alter = timedelta(minutes=motor.kerzen_minuten + 30)
    daten = {t: k for t, k in geladen.items() if t in handelbar
             and len(k) >= motor.aufwaermen + 2 and jetzt - k[-1]["zeit"] <= max_alter}

    if kandidaten_merken:
        letzte_kandidaten[:] = kandidaten_bestimmen(daten, depot.positionen, motor)

    # Laden dauert, gehandelt wird erst danach unter der Sperre
    with sperre or nullcontext():
        kurse = {t: p["einstandskurs"] for t, p in depot.positionen.items()}
        kurse.update({t: k[-1]["close"] for t, k in geladen.items() if k})  # letzter bekannter Kurs
        handelbare_kurse = {t: kurse[t] for t in daten}                     # nur damit wird gehandelt
        darf_kaufen = kaeufe_erlaubt(jetzt, depot.gesamtwert(kurse), tagesstart, motor)

        for meldung in (wunsch_verkauf_pruefen(depot, handelbare_kurse, jetzt),
                        notbremse_pruefen(depot, kurse, jetzt, handelbare_kurse)):
            if meldung:
                meldungen.append(meldung)
        # Notbremse aktiv: nichts mehr handeln, bis du sie aufhebst
        for ticker in [] if depot.pausiert else reihenfolge({t: k[-2] for t, k in daten.items()}, depot.positionen, motor):
            kerzen = daten[ticker]
            # Die letzte Kerze läuft noch, Signale daher auf den abgeschlossenen Kerzen
            meldung = ticker_pruefen(depot, motor, ticker, kerzen[-2], kerzen[-3], kurse[ticker],
                                     jetzt, darf_kaufen, depot.gesamtwert(kurse), handelbare_kurse)
            if meldung:
                meldungen.append(meldung)

        halten = depot.vergleichswert(kurse, jetzt)  # legt beim ersten Mal den Startkurs fest
        depot.speichern()
        # Nur eintragen, wenn alle gehaltenen Werte einen Kurs haben. Sonst würde die Verlaufskurve
        # bei einem Yahoo-Ausfall falsche Zacken zeigen (Bewertung zum Kaufpreis).
        if all(t in geladen and geladen[t] for t in depot.positionen):
            verlauf_eintragen(verlauf_datei or config.VERLAUF_DATEI, jetzt, depot.gesamtwert(kurse), halten)
    return kurse, meldungen, len(daten)


def kandidaten_bestimmen(daten: dict[str, list[dict]], positionen: dict, motor: Motor) -> list[dict]:
    """Die nicht gehaltenen Werte, die einem Kauf am nächsten sind (für die Erklärung auf der Webseite)."""
    liste = []
    for ticker, kerzen in daten.items():
        k = kerzen[-2]  # abgeschlossene Kerze, wie beim Handeln
        if ticker in positionen or k.get("ema_lang") is None:
            continue
        liste.append({
            "ticker": ticker,
            "name": config.WATCHLIST.get(ticker, ticker),
            "momentum": k.get("momentum"),
            "trend_auf": k["ema_kurz"] > k["ema_lang"],
            "abstand": k["ema_kurz"] / k["ema_lang"] - 1,  # schneller vs. langsamer Durchschnitt
            "rsi": k["rsi"],
            "kaufbereit": motor.einstieg == "momentum" and momentum_bedingung(k, motor),
        })
    if motor.einstieg == "momentum":
        liste.sort(key=lambda e: e["momentum"] if e["momentum"] is not None else -1, reverse=True)
    else:
        liste.sort(key=lambda e: e["abstand"], reverse=True)
    return liste[:KANDIDATEN_ANZAHL]


class Bot:
    """Die Dauerschleife. Läuft im Hintergrund, bis `stoppen()` aufgerufen wird."""

    def __init__(self, depot: Depot, melden=print, sperre=None):
        self.depot = depot
        self.melden = melden
        self.sperre = sperre
        self.kurse: dict[str, float] = {}
        self.letzte_runde: datetime | None = None
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    @property
    def laeuft(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def starten(self):
        if self.laeuft:
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self.schleife, daemon=True)
        self._thread.start()

    def stoppen(self):
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=30)
        self.melden("Bot gestoppt.")

    def schleife(self):
        self.melden("Bot gestartet.")
        self._tag, self._tagesstart, self._geschlossen_gemeldet = None, self.depot.bargeld, False
        while not self._stop.is_set():
            # Egal welcher Fehler: die Schleife darf nie sterben, sonst handelt der Bot unbemerkt nicht mehr
            try:
                warten = self._durchlauf()
            except Exception as fehler:
                self.melden(f"Fehler in der Prüfrunde, neuer Versuch in 1 Minute: {fehler!r}")
                warten = 60
            self._stop.wait(warten)

    def _durchlauf(self) -> int:
        """Ein Durchlauf der Dauerschleife. Gibt zurück, wie viele Sekunden bis zum nächsten gewartet wird."""
        jetzt = datetime.now(ZONE)
        krypto = any(config.rund_um_die_uhr(t) for t in config.WATCHLIST)
        if not boerse_offen(jetzt) and not krypto:
            if not self._geschlossen_gemeldet:
                self.melden(f"Börse geschlossen, warte auf Öffnung (Mo-Fr {config.BOERSE_AUF}-{config.BOERSE_ZU}) ...")
                self._geschlossen_gemeldet = True
            return 60
        if self._geschlossen_gemeldet:
            self.melden("Börse offen, Bot beobachtet die Kurse.")
            self._geschlossen_gemeldet = False
        if jetzt.date() != self._tag:
            self._tag = jetzt.date()
            self._tagesstart = self.depot.gesamtwert({})
        motor = aktiver_motor()  # jede Runde neu, damit ein Wechsel auf der Webseite sofort greift
        self.kurse, meldungen, anzahl = runde(self.depot, motor, self._tagesstart, self.sperre)
        self.letzte_runde = jetzt
        for m in meldungen:
            self.melden(m)
        wert = self.depot.gesamtwert(self.kurse)
        self.melden(f"Prüfrunde fertig ({motor.titel}): Depot {wert:,.2f} EUR, "
                    f"Kurse für {anzahl}/{len(config.WATCHLIST)} Werte")
        return motor.pruef_abstand


def main():
    depot = Depot(config.DEPOT_DATEI, config.TRADES_DATEI)
    print("DEMO-TRADING-BOT (nur Spielgeld). Beenden mit Strg+C.")
    bot = Bot(depot, lambda text: print(f"[{datetime.now(ZONE):%d.%m. %H:%M}] {text}"))
    try:
        bot.schleife()
    except KeyboardInterrupt:
        depot.speichern()
        print("\nBot gestoppt, Depot gespeichert.")


if __name__ == "__main__":
    main()
