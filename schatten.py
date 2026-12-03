"""Schatten-Depots: Jeder Motor handelt live mit einem eigenen, unsichtbaren Spielgeld-Depot mit.
Dazu ein Depot, das am Start einfach den Vergleichs-ETF (MSCI World) kauft und liegen lässt.

So siehst du nach ein paar Wochen an echten Kursen statt an Rückblick-Tests, welcher Motor am besten läuft.
Die Schatten-Depots handeln ohne Notbremse (reine Leistung des Motors) und schicken keine Nachrichten.
Alles liegt im Ordner schatten/ und wird nur von der Cloud-Runde (cloud_runde.py) fortgeschrieben.
"""

import csv
import json
import os
from datetime import datetime, timedelta

import config
from bot import runde
from depot import Depot, verlauf_lesen
from strategie import motor_laden

ORDNER = "schatten"
VERLAUF = os.path.join(ORDNER, "verlauf.csv")
HALTEN = os.path.join(ORDNER, "halten.json")
HALTEN_NAME = "halten"
VERLAUF_PUNKTE = 400  # so viele Punkte bekommt die Webseite höchstens


def _pfad(name: str, datei: str) -> str:
    return os.path.join(ORDNER, name, datei)


def depot_laden(name: str) -> Depot:
    os.makedirs(os.path.join(ORDNER, name), exist_ok=True)
    depot = Depot(_pfad(name, "depot.json"), _pfad(name, "trades.csv"))
    depot.notbremse_aus = True
    depot.pausiert = None  # falls doch einmal gesetzt: Schatten-Depots pausieren nie
    return depot


def _tagesstart(name: str, jetzt: datetime) -> float:
    heute = f"{jetzt:%Y-%m-%d}"
    vorher = [v["wert"] for v in verlauf_lesen(_pfad(name, "verlauf.csv")) if v["zeit"][:10] < heute]
    return vorher[-1] if vorher else config.STARTKAPITAL


def halten_wert(kurse: dict[str, float], jetzt: datetime) -> float | None:
    """ETF kaufen und liegen lassen: beim ersten Mal alles (abzüglich Gebühr und Spread) in den ETF, auch Bruchstücke."""
    kurs = kurse.get(config.VERGLEICH_ETF)
    if os.path.exists(HALTEN):
        with open(HALTEN, encoding="utf-8") as f:
            h = json.load(f)
    elif kurs:
        kaufkurs = kurs * (1 + config.SPREAD / 2)
        h = {"stueck": (config.STARTKAPITAL - config.GEBUEHR_PRO_ORDER) / kaufkurs, "kaufkurs": kaufkurs,
             "seit": f"{jetzt:%Y-%m-%d %H:%M}"}
        os.makedirs(ORDNER, exist_ok=True)
        with open(HALTEN, "w", encoding="utf-8") as f:
            json.dump(h, f)
    else:
        return None
    return h["stueck"] * (kurs or h["kaufkurs"])


def runde_fuer_alle(jetzt: datetime, melden=print) -> None:
    """Eine Prüfrunde für jeden Motor im eigenen Schatten-Depot, dann eine Zeile im gemeinsamen Verlauf.
    Ein Fehler bei einem Motor hält die anderen nicht auf."""
    werte: dict[str, float] = {}
    alle_kurse: dict[str, float] = {}
    for name in config.MOTOREN:
        try:
            depot = depot_laden(name)
            kurse, meldungen, _ = runde(depot, motor_laden(name), _tagesstart(name, jetzt),
                                        verlauf_datei=_pfad(name, "verlauf.csv"), kandidaten_merken=False)
            alle_kurse.update(kurse)
            werte[name] = depot.gesamtwert(kurse)
            for m in meldungen:
                if m.startswith(("KAUF", "VERKAUF")):
                    melden(f"Schatten {config.MOTOREN[name]['titel']}: {m}")
        except Exception as fehler:  # noqa: BLE001
            print(f"Schatten-Depot {name}: Fehler {fehler!r}")
    wert = halten_wert(alle_kurse, jetzt)
    if wert is not None:
        werte[HALTEN_NAME] = wert
    if werte:
        verlauf_schreiben(jetzt, werte)


def verlauf_schreiben(jetzt: datetime, werte: dict[str, float]):
    spalten = list(config.MOTOREN) + [HALTEN_NAME]
    neu = not os.path.exists(VERLAUF)
    if not neu:  # neue Motoren dazugekommen? Dann Kopfzeile erweitern
        with open(VERLAUF, encoding="utf-8") as f:
            zeilen = list(csv.DictReader(f, delimiter=";"))
            alte = list(zeilen[0].keys()) if zeilen else []
        if alte and any(s not in alte for s in spalten):
            with open(VERLAUF, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, ["zeit"] + spalten, delimiter=";", extrasaction="ignore")
                w.writeheader()
                w.writerows(zeilen)
    with open(VERLAUF, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["zeit"] + spalten, delimiter=";", extrasaction="ignore")
        if neu:
            w.writeheader()
        w.writerow({"zeit": f"{jetzt:%Y-%m-%d %H:%M}", **{k: f"{v:.2f}" for k, v in werte.items()}})


def renditen(tage: int, jetzt: datetime) -> dict[str, float]:
    """Ergebnis jedes Schatten-Depots in den letzten `tage` Tagen (nur Depots, die schon so lange laufen)."""
    if not os.path.exists(VERLAUF):
        return {}
    with open(VERLAUF, encoding="utf-8") as f:
        zeilen = list(csv.DictReader(f, delimiter=";"))
    if not zeilen:
        return {}
    grenze = f"{jetzt - timedelta(days=tage):%Y-%m-%d %H:%M}"
    ergebnis = {}
    for name in config.MOTOREN:
        werte = [(z["zeit"], float(z[name])) for z in zeilen if z.get(name)]
        vorher = [w for z, w in werte if z <= grenze]
        if vorher and werte:  # es muss einen Wert von vor `tage` Tagen geben
            ergebnis[name] = werte[-1][1] / vorher[-1] - 1
    return ergebnis


def bester_motor(aktuell: str, jetzt: datetime) -> tuple[str, dict[str, float]] | None:
    """Der Motor, auf den der echte Bot wechseln sollte, oder None (aktueller ist gut genug / zu wenig Daten)."""
    r = renditen(config.AUTO_MOTOR_TAGE, jetzt)
    if len(r) < 2:
        return None
    bester = max(r, key=r.get)
    if bester == aktuell or r[bester] <= 0:
        return None
    if r[bester] - r.get(aktuell, float("-inf")) < config.AUTO_MOTOR_VORSPRUNG:
        return None
    return bester, r


def uebersicht() -> dict | None:
    """Für die Webseite: Stand jedes Schatten-Depots und der gemeinsame Verlauf."""
    if not os.path.exists(VERLAUF):
        return None
    with open(VERLAUF, encoding="utf-8") as f:
        zeilen = list(csv.DictReader(f, delimiter=";"))
    if not zeilen:
        return None
    depots = []
    for name in list(config.MOTOREN) + [HALTEN_NAME]:
        werte = [float(z[name]) for z in zeilen if z.get(name)]
        if not werte:
            continue
        eintrag = {"name": name, "wert": werte[-1], "gesamt": werte[-1] - config.STARTKAPITAL,
                   "prozent": werte[-1] / config.STARTKAPITAL - 1,
                   "seit": next(z["zeit"] for z in zeilen if z.get(name))}
        if name == HALTEN_NAME:
            eintrag.update(titel=f"{config.WATCHLIST.get(config.VERGLEICH_ETF, 'ETF')} halten", trades=1,
                           positionen=[config.WATCHLIST.get(config.VERGLEICH_ETF, config.VERGLEICH_ETF)])
        else:
            depot = depot_laden(name)
            trades = []
            if os.path.exists(_pfad(name, "trades.csv")):
                with open(_pfad(name, "trades.csv"), encoding="utf-8-sig") as f:
                    trades = list(csv.DictReader(f, delimiter=";"))
            gewinne = [float(t["gewinn"]) for t in trades if t["art"] == "VERKAUF"]
            eintrag.update(titel=config.MOTOREN[name]["titel"], trades=len(trades),
                           gewinn_trades=sum(g > 0 for g in gewinne), verkaeufe=len(gewinne),
                           positionen=[config.WATCHLIST.get(t, t) for t in depot.positionen],
                           letzter_trade=trades[-1]["zeit"][:16] if trades else None)
        depots.append(eintrag)
    depots.sort(key=lambda d: -d["wert"])
    schritt = max(1, len(zeilen) // VERLAUF_PUNKTE)
    punkte = zeilen[::schritt] + ([zeilen[-1]] if (len(zeilen) - 1) % schritt else [])
    return {
        "seit": zeilen[0]["zeit"],
        "stand": zeilen[-1]["zeit"],
        "depots": depots,
        "verlauf": [{"zeit": z["zeit"], **{d["name"]: float(z[d["name"]]) if z.get(d["name"]) else None
                                           for d in depots}} for z in punkte],
    }
