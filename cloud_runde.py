"""Eine einzelne Prüfrunde für GitHub (läuft dort alle 15 Minuten, auch wenn dein PC aus ist).

Aufruf:  python cloud_runde.py
Speichert den neuen Stand in depot.json, trades.csv, verlauf.csv und protokoll.json
und legt die Webseite samt Daten im Ordner public/ ab (wird von GitHub Pages veröffentlicht).
"""

import json
import os
import shutil
import traceback
from datetime import datetime, timedelta

import benachrichtigung
import daten
import handel
import lagebericht
import nachrichten
import termine
import schatten
import config
from benachrichtigung import (eingerichtet, morgengruss_melden, notbremse_melden, senden, stand_melden, tagesabschluss_melden, wochenbericht_melden,
                              telegram_befehle_holen, telegram_einrichten, trade_melden, willkommen_melden,
                              wunsch_verkauf_melden)
import bot
from bot import ZONE, boerse_offen, runde
from handel import uhrzeit
from daten import fuer_alle, marktueberblick
from depot import Depot, verlauf_lesen
from strategie import aktiver_motor, motor_waehlen
from uebersicht import status_bauen

FREIGABE_DATEI = "notbremse_aufheben.txt"
PROTOKOLL_DATEI = "protokoll.json"
PROTOKOLL_MAX = 200
AUSGABE_ORDNER = "public"


def protokoll_laden() -> list[dict]:
    if not os.path.exists(PROTOKOLL_DATEI):
        return []
    with open(PROTOKOLL_DATEI, encoding="utf-8") as f:
        return json.load(f)


def tagesstart_ermitteln(jetzt: datetime) -> float:
    """Depotwert zum Ende des letzten Handelstags (für das Tagesverlust-Limit)."""
    heute = f"{jetzt:%Y-%m-%d}"
    vor_heute = [v["wert"] for v in verlauf_lesen(config.VERLAUF_DATEI) if v["zeit"][:10] < heute]
    return vor_heute[-1] if vor_heute else config.STARTKAPITAL


PAUSE_MELDEN_AB = timedelta(hours=3)  # so lange ohne Prüfrunde: Bescheid geben, sobald es wieder läuft


def sicher(name: str, funktion, *argumente, standard=None):
    """Führt einen Teil der Runde aus. Ein Fehler darin wird protokolliert, hält aber den Rest nicht auf."""
    try:
        return funktion(*argumente)
    except Exception:
        print(f"FEHLER in {name} (die Runde läuft weiter):")
        traceback.print_exc()
        fehler_in_runde.append(name)
        return standard


fehler_in_runde: list[str] = []


def main():
    jetzt = datetime.now(ZONE)
    daten.zwischenspeicher = {}  # Kurse nur einmal pro Runde laden, auch für die Schatten-Depots
    # Öffentliche Schlagzeilen für die News-Motoren (nur wenn ein Motor sie nutzt, zwischengespeichert für 1 Stunde)
    handel.news_stimmung = nachrichten.stimmung_wert
    # Keine Käufe kurz vor Quartalszahlen (nur mit Finnhub-Schlüssel, sonst aus)
    handel.termin_sperre = termine.kauf_gesperrt if termine.eingerichtet() else None
    depot = Depot(config.DEPOT_DATEI, config.TRADES_DATEI)
    protokoll = protokoll_laden()

    def melden(text: str):
        protokoll.insert(0, {"zeit": f"{jetzt:%d.%m. %H:%M}", "text": text})
        print(text)

    gemerkt = gemerktes_laden()

    # Einmalig in Telegram einrichten: Befehlsliste und Menü-Knopf "📊 Depot" (öffnet die Webseite)
    einrichtung = f"v1 {config.WEBSEITE_URL}"
    if gemerkt.get("telegram_einrichtung") != einrichtung and sicher("Telegram-Einrichtung", telegram_einrichten):
        gemerkt["telegram_einrichtung"] = einrichtung
        print("Telegram eingerichtet: Befehlsliste und Menü-Knopf.")

    # Freigabe nach der Notbremse: Datei notbremse_aufheben.txt bei GitHub anlegen
    if os.path.exists(FREIGABE_DATEI):
        os.remove(FREIGABE_DATEI)
        if depot.pausiert:
            weiter_handeln(depot, melden)

    # Deine Befehle aus Telegram (/verkaufen, /weiter, /stand, /hilfe)
    alter_offset = gemerkt.get("telegram_offset", 0)
    befehle, gemerkt["telegram_offset"] = sicher("Telegram-Befehle", telegram_befehle_holen, alter_offset,
                                                 standard=([], alter_offset))
    stand_gewuenscht = False
    for befehl in befehle:
        stand_gewuenscht |= bool(sicher(f"Befehl {befehl}", befehl_ausfuehren, befehl, depot, jetzt, melden))

    # Lange Pause (GitHub hat den Bot nicht gestartet)? Dann Bescheid geben, dass es wieder läuft.
    sicher("Pausen-Meldung", pause_melden, jetzt, gemerkt)
    # Montags: auf den Motor wechseln, der im Live-Vergleich klar vorne liegt
    sicher("Motorwahl", motorwahl_pruefen, jetzt, gemerkt, melden)

    kurse: dict[str, float] = {}
    anzahl = None  # Werte mit aktuellen Kursen in dieser Runde
    # Zur Börsenzeit wird alles geprüft, sonst nur Krypto (läuft rund um die Uhr)
    if boerse_offen(jetzt) or any(config.rund_um_die_uhr(t) for t in config.WATCHLIST):
        motor = aktiver_motor()
        try:
            kurse, meldungen, anzahl = runde(depot, motor, tagesstart_ermitteln(jetzt))
        except Exception as fehler:
            traceback.print_exc()
            fehler_in_runde.append("Prüfrunde")
            melden(f"Fehler in der Prüfrunde, nächster Versuch in der nächsten Runde: {fehler!r}")
            kurse, meldungen, anzahl = {}, [], 0
        for m in meldungen:
            melden(m)
        # Kandidaten merken; nachts (nur Krypto) bleiben die Aktien vom letzten Handelstag stehen
        if bot.letzte_kandidaten and (boerse_offen(jetzt) or not gemerkt.get("kandidaten")):
            gemerkt["kandidaten"] = {"zeit": f"{jetzt:%d.%m. %H:%M}", "liste": list(bot.letzte_kandidaten)}
        melden(f"Prüfrunde fertig ({motor.titel}): Depot {depot.gesamtwert(kurse):,.2f} EUR, "
               f"Kurse für {anzahl}/{len(config.WATCHLIST)} Werte")
        # Warnung aufs Handy, wenn zur Börsenzeit die meisten Kurse fehlen (höchstens einmal pro Tag)
        if boerse_offen(jetzt) and uhrzeit(jetzt) >= "09:30" and anzahl < len(config.WATCHLIST) / 2 \
                and gemerkt.get("kurswarnung") != f"{jetzt:%Y-%m-%d}":
            sicher("Kurswarnung", senden, "⚠️ Kursdaten fehlen", f"Ich habe gerade nur für {anzahl} von {len(config.WATCHLIST)} Werten "
                   "aktuelle Kurse bekommen (Yahoo antwortet schlecht). Ohne Kurse handle ich diese Werte nicht. "
                   "Ich versuche es in der nächsten Runde wieder.")
            gemerkt["kurswarnung"] = f"{jetzt:%Y-%m-%d}"
        # Bei einem Komplett-Verkauf eine Sammelmeldung statt vieler einzelner
        if any(m.startswith("VERKAUF AUF WUNSCH") for m in meldungen):
            sicher("Verkaufs-Meldung", wunsch_verkauf_melden, depot.trades, depot.gesamtwert(kurse))
        elif any(m.startswith("NOTBREMSE") for m in meldungen):
            sicher("Notbremsen-Meldung", notbremse_melden, depot.pausiert, depot.gesamtwert(kurse))
        elif config.NACHRICHT_BEI_TRADES:
            for trade in depot.trades:  # nur die Trades dieser Runde
                sicher("Trade-Meldung", trade_melden, trade, depot.gesamtwert(kurse), depot.gewinnkonto)
    else:
        print("Börse geschlossen, keine Prüfrunde.")

    markt, fehler = sicher("Marktübersicht", fuer_alle, marktueberblick, config.WATCHLIST, standard=({}, {}))
    if fehler:
        print(f"Marktdaten nicht geladen für: {', '.join(fehler)}")
    # Schatten-Depots: jeder Motor handelt unsichtbar mit eigenem Spielgeld mit (nutzt die schon geladenen Kurse)
    if boerse_offen(jetzt) or any(config.rund_um_die_uhr(t) for t in config.WATCHLIST):
        sicher("Schatten-Depots", schatten.runde_fuer_alle, jetzt)
    for ticker in depot.positionen:
        if ticker not in kurse and ticker in markt:
            kurse[ticker] = markt[ticker]["kurs"]

    with open(PROTOKOLL_DATEI, "w", encoding="utf-8") as f:
        json.dump(protokoll[:PROTOKOLL_MAX], f, ensure_ascii=False, indent=1)

    status = sicher("Webseiten-Daten", lambda: status_bauen(
        depot.positionen, depot.bargeld, kurse,
        markt=[markt[t] for t in config.WATCHLIST if t in markt],
        protokoll=protokoll[:PROTOKOLL_MAX],
        bot_laeuft=True,
        letzte_runde=f"{jetzt:%d.%m. %H:%M}",
        letzte_runde_iso=jetzt.isoformat(),
        autostart=False,
        backtest={"laeuft": False, "motor": None, "fehler": None},
        cloud=True,
        pausiert=depot.pausiert,
        verkauf_angefordert=depot.verkauf_angefordert,
        gewinnkonto=depot.gewinnkonto,
        kandidaten=gemerkt.get("kandidaten"),
        notbremse_grenze=depot.notbremse_grenze(),
        schatten=sicher("Schatten-Übersicht", schatten.uebersicht),
    ))
    if status is not None:
        sicher("Webseite schreiben", webseite_schreiben, status, jetzt)
        nachrichten_pruefen(status, jetzt, gemerkt, anzahl, stand_gewuenscht)

    # Zur Kontrolle (ohne Zugangsdaten): welche Wege eingerichtet sind, letzte Nachricht, letzter Fehler
    gemerkt["eingerichtet"] = eingerichtet() or "keine"
    gemerkt["letzte_runde_iso"] = jetzt.isoformat()
    if benachrichtigung.letzte_nachricht:
        gemerkt["letzte_nachricht"] = f"{jetzt:%d.%m. %H:%M}: {benachrichtigung.letzte_nachricht}"
        if not benachrichtigung.letzter_fehler:
            gemerkt.pop("letzter_fehler", None)  # alter Fehler ist erledigt, es klappt wieder
    if benachrichtigung.letzter_fehler:
        gemerkt["letzter_fehler"] = f"{jetzt:%d.%m. %H:%M}: {benachrichtigung.letzter_fehler}"
    sicher("News speichern", nachrichten.speichern)
    if fehler_in_runde:
        gemerkt["letzte_teilfehler"] = f"{jetzt:%d.%m. %H:%M}: {', '.join(fehler_in_runde)}"
    with open(config.BENACHRICHTIGUNG_DATEI, "w", encoding="utf-8") as f:
        json.dump(gemerkt, f)


def webseite_schreiben(status: dict, jetzt: datetime):
    os.makedirs(AUSGABE_ORDNER, exist_ok=True)
    # „Wie läuft's?“ mit echter Stimme. Klappt das nicht, liest die Webseite mit der Gerätestimme vor.
    anfaenge = sicher("Sprachdatei", lagebericht.sprachdatei_erzeugen, status["lagebericht"]["saetze"],
                      os.path.join(AUSGABE_ORDNER, "lage.mp3"))
    if anfaenge is not None:
        status["lagebericht"].update(audio=f"lage.mp3?v={int(jetzt.timestamp())}", anfaenge=anfaenge)
        print("Sprachdatei für „Wie läuft's?“ erzeugt.")
    with open(os.path.join(AUSGABE_ORDNER, "status.json"), "w", encoding="utf-8") as f:
        json.dump(status, f, ensure_ascii=False, default=str)
    shutil.copy(os.path.join("web", "index.html"), os.path.join(AUSGABE_ORDNER, "index.html"))
    print(f"Webseiten-Daten geschrieben: {AUSGABE_ORDNER}/status.json")


def nachrichten_pruefen(status: dict, jetzt: datetime, gemerkt: dict, anzahl: int | None, stand_gewuenscht: bool):
    """Alle geplanten Nachrichten. Jede ist für sich abgesichert: hakt eine, kommen die anderen trotzdem."""
    if stand_gewuenscht:
        sicher("Stand-Nachricht", stand_melden, status, f"{jetzt:%Y-%m-%d}")
    wege = eingerichtet()
    print(f"Handy-Nachrichten eingerichtet: {wege or 'keine'}")
    # Einmalig, sobald ein Nachrichtenweg neu eingerichtet ist: Willkommens-Nachricht als Test
    if wege and gemerkt.get("willkommen") != wege and sicher("Willkommen", willkommen_melden, status, wege):
        gemerkt["willkommen"] = wege
        print(f"Willkommens-Nachricht gesendet ({wege}).")
    if config.NACHRICHT_TAGESABSCHLUSS:
        sicher("Tagesabschluss", tagesabschluss_pruefen, jetzt, status, gemerkt)
    sicher("Zwischenstand", zwischenstand_pruefen, jetzt, status, gemerkt)
    sicher("Morgengruß", morgengruss_pruefen, jetzt, status, gemerkt, anzahl)
    sicher("Wochenbericht", wochenbericht_pruefen, jetzt, status, gemerkt)


def motorwahl_pruefen(jetzt: datetime, gemerkt: dict, melden):
    """Einmal pro Woche (montags, erste Runde): Liegt ein anderer Motor im Live-Vergleich klar vorne, wechseln."""
    if not config.AUTO_MOTORWAHL or jetzt.weekday() != 0:
        return
    jahr, woche, _ = jetzt.isocalendar()
    kennung = f"{jahr}-KW{woche:02d}"
    if gemerkt.get("motorwahl") == kennung:
        return
    gemerkt["motorwahl"] = kennung
    alt = aktiver_motor()
    wahl = schatten.bester_motor(alt.name, jetzt)
    if not wahl:
        print("Motorwahl: aktueller Motor bleibt (kein anderer klar besser oder zu wenig Daten).")
        return
    neu, r = wahl
    motor_waehlen(neu)
    titel_neu = config.MOTOREN[neu]["titel"]
    rangliste = "\n".join(f"• {config.MOTOREN[n]['titel']}: {r[n] * 100:+.1f} %".replace(".", ",")
                          for n in sorted(r, key=r.get, reverse=True))
    melden(f"Motorwechsel: {alt.titel} -> {titel_neu} (Live-Vergleich der letzten {config.AUTO_MOTOR_TAGE} Tage)")
    senden(f"🔄 Neuer Motor: {titel_neu}",
           f"Im Live-Vergleich der letzten {config.AUTO_MOTOR_TAGE} Tage lag {titel_neu} klar vorne, "
           f"deshalb fahre ich ab jetzt mit ihm statt mit {alt.titel}.\n\n{rangliste}\n\n"
           "Werte des alten Motors verkaufe ich, sobald sie die Plätze des neuen blockieren. "
           "Zurückwechseln: in motor.txt bei GitHub den alten Namen eintragen.")


def pause_melden(jetzt: datetime, gemerkt: dict):
    """War der Bot länger nicht aktiv (GitHub hat ihn nicht gestartet), kurz Bescheid geben."""
    letzte = gemerkt.get("letzte_runde_iso")
    if not letzte or not eingerichtet():
        return
    pause = jetzt - datetime.fromisoformat(letzte)
    if pause < PAUSE_MELDEN_AB:
        return
    stunden = pause.total_seconds() / 3600
    senden("⚠️ Ich war eine Weile weg",
           f"GitHub hat mich {stunden:.0f} Stunden lang nicht gestartet (letzte Prüfung "
           f"{datetime.fromisoformat(letzte):%d.%m. %H:%M} Uhr). In der Zeit habe ich nichts gekauft oder verkauft.\n"
           "Jetzt laufe ich wieder und prüfe wie gewohnt.")
    print(f"Pausen-Meldung gesendet ({stunden:.1f} Std.).")


BEFEHLE_VERKAUFEN = {"/verkaufen", "verkaufen", "alles verkaufen", "/raus", "raus"}
BEFEHLE_WEITER = {"/weiter", "weiter"}
BEFEHLE_STAND = {"/stand", "stand"}
BEFEHLE_SEITE = {"/seite", "seite", "/webseite", "webseite", "link"}
HILFE = ("Das kannst du mir schreiben:\n"
         "/stand – ich schicke dir den aktuellen Stand\n"
         "/seite – Link zur Webseite\n"
         "/verkaufen – ich verkaufe alle Aktien und pausiere\n"
         "/weiter – ich handle wieder nach meinen Regeln\n"
         "/hilfe – diese Übersicht\n\n"
         "Unten links im Chat öffnet der Knopf „📊 Depot“ die Webseite direkt hier in Telegram.\n\n"
         "Ich lese deine Nachrichten rund um die Uhr, je nach GitHub alle 15–60 Minuten. "
         "Aktien und ETFs handle ich zur Börsenzeit (Mo–Fr 9:00–17:30), Krypto jederzeit.")


def befehl_ausfuehren(befehl: str, depot: Depot, jetzt: datetime, melden) -> bool:
    """Führt einen Telegram-Befehl aus. Gibt True zurück, wenn der Stand geschickt werden soll."""
    wort = befehl.split("@")[0]  # "/verkaufen@Trading_arbes_bot" -> "/verkaufen"
    if wort in BEFEHLE_VERKAUFEN:
        if not depot.positionen:
            senden("Nichts zu verkaufen", "Ich habe gerade keine Aktien. Alles liegt als Bargeld bereit.")
            return False
        depot.verkauf_angefordert = f"{jetzt:%Y-%m-%d %H:%M}"
        depot.speichern()
        melden("Verkauf aller Aktien per Telegram angefordert.")
        if boerse_offen(jetzt):
            senden("👍 Verstanden: Ich verkaufe jetzt alles", "Die Bestätigung kommt gleich.")
        else:
            senden("👍 Verstanden: Ich verkaufe alles",
                   "Krypto verkaufe ich sofort. Aktien und ETFs verkaufe ich, sobald die Börse öffnet "
                   "(Mo–Fr 9:00 Uhr). Danach pausiere ich, bis du /weiter schreibst. Abbrechen: /weiter")
    elif wort in BEFEHLE_WEITER:
        if depot.pausiert or depot.verkauf_angefordert:
            weiter_handeln(depot, melden)
        else:
            senden("Läuft schon", "Ich bin nicht pausiert und handle ganz normal.")
    elif wort in BEFEHLE_STAND:
        return True
    elif wort in BEFEHLE_SEITE:
        senden("🌐 Deine Webseite", "Hier siehst du alles im Detail: Cockpit, Depot, Gewinne und Kalender.\n"
               "Tipp: Unten links im Chat öffnet der Knopf „📊 Depot“ die Seite direkt in Telegram.")
    else:
        senden("Hallo! 👋", HILFE)
    return False


def weiter_handeln(depot: Depot, melden):
    """Pause bzw. angeforderten Verkauf aufheben."""
    try:
        text = depot.freigeben()
    except ValueError as grund:
        melden(f"Freigabe abgelehnt: {grund}")
        senden("⛔ Untergrenze erreicht", f"{grund}\nSo schütze ich dein Spielgeld vor weiteren Verlusten.")
        return
    melden(f"Pause aufgehoben, der Bot handelt wieder. {text}".strip())
    senden("✅ Weiter geht's", f"Ich handle ab jetzt wieder nach meinen Regeln. {text}".strip(), tags=["white_check_mark"])


def gemerktes_laden() -> dict:
    if not os.path.exists(config.BENACHRICHTIGUNG_DATEI):
        return {}
    with open(config.BENACHRICHTIGUNG_DATEI, encoding="utf-8") as f:
        return json.load(f)


def wochenbericht_pruefen(jetzt: datetime, status: dict, gemerkt: dict):
    """Einmal pro Woche: freitags nach Börsenschluss, sonst spätestens am Wochenende."""
    if not eingerichtet():
        return
    if not (jetzt.weekday() == 4 and uhrzeit(jetzt) >= config.BOERSE_ZU) and jetzt.weekday() < 5:
        return
    jahr, woche, _ = jetzt.isocalendar()
    kennung = f"{jahr}-KW{woche:02d}"
    if gemerkt.get("wochenbericht") == kennung:
        return
    montag = f"{jetzt - timedelta(days=jetzt.weekday()):%Y-%m-%d}"
    verlauf = verlauf_lesen(config.VERLAUF_DATEI)
    if not any(v["zeit"][:10] >= montag for v in verlauf):
        return  # diese Woche lief der Bot nicht
    vorher = [v["halten"] for v in verlauf if v["zeit"][:10] < montag and v.get("halten")]
    diese_woche = [v["halten"] for v in verlauf if v["zeit"][:10] >= montag and v.get("halten")]
    etf_start = vorher[-1] if vorher else (diese_woche[0] if diese_woche else None)
    wochenbericht_melden(status, montag, etf_start)
    gemerkt["wochenbericht"] = kennung
    print("Wochenbericht gesendet.")


def morgengruss_pruefen(jetzt: datetime, status: dict, gemerkt: dict, anzahl: int | None):
    """Jeden Morgen ab MORGENGRUSS_AB einmal: "Ich laufe" + Ziele + Wochenplan (bis 12 Uhr, danach nicht mehr)."""
    heute = f"{jetzt:%Y-%m-%d}"
    if not eingerichtet() or not config.MORGENGRUSS_AB or gemerkt.get("morgengruss") == heute:
        return
    if not config.MORGENGRUSS_AB <= uhrzeit(jetzt) < "12:00":
        return
    try:
        montag = f"{jetzt - timedelta(days=jetzt.weekday()):%Y-%m-%d}"
        verlauf = verlauf_lesen(config.VERLAUF_DATEI)
        vorher = [v["halten"] for v in verlauf if v["zeit"][:10] < montag and v.get("halten")]
        jetzt_etf = (status.get("vergleich") or {}).get("wert")
        etf_woche = jetzt_etf - vorher[-1] if vorher and jetzt_etf else None
        morgengruss_melden(status, jetzt, anzahl, etf_woche)
    except Exception as fehler:  # eine Nachricht darf den Bot nie aufhalten
        print(f"Morgengruß nicht gesendet: {fehler!r}")
        return
    gemerkt["morgengruss"] = heute
    print("Morgengruß gesendet.")


def zwischenstand_pruefen(jetzt: datetime, status: dict, gemerkt: dict):
    """An Handelstagen zu den eingestellten Uhrzeiten (z. B. 12:00) einmal den Stand schicken."""
    if not eingerichtet() or not boerse_offen(jetzt):
        return
    heute = f"{jetzt:%Y-%m-%d}"
    faellig = [u for u in config.ZWISCHENSTAND_UM if uhrzeit(jetzt) >= u]
    if not faellig or gemerkt.get("zwischenstand") == f"{heute} {faellig[-1]}":
        return
    stand_melden(status, heute, titel=f"🕛 Zwischenstand {faellig[-1]} Uhr")
    gemerkt["zwischenstand"] = f"{heute} {faellig[-1]}"
    print("Zwischenstand gesendet.")


def tagesabschluss_pruefen(jetzt: datetime, status: dict, gemerkt: dict):
    """Einmal pro Handelstag nach Börsenschluss eine Zusammenfassung aufs Handy."""
    heute = f"{jetzt:%Y-%m-%d}"
    if not eingerichtet() or jetzt.weekday() >= 5 or uhrzeit(jetzt) < config.BOERSE_ZU:
        return
    if not any(v["zeit"][:10] == heute for v in verlauf_lesen(config.VERLAUF_DATEI)):
        return  # heute keine Prüfrunde gelaufen (z. B. Feiertag)
    if gemerkt.get("tagesabschluss") == heute:
        return
    tagesabschluss_melden(status, heute)
    gemerkt["tagesabschluss"] = heute
    print("Tagesabschluss gesendet.")


if __name__ == "__main__":
    main()
