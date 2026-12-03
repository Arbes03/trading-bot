"""Öffentliche Nachrichten zu Aktien und zum Markt (Google News, kostenlos, ohne Anmeldung).

Nur öffentlich erschienene Schlagzeilen, keine Gerüchte oder Leaks: Handeln mit nicht öffentlichen
Informationen wäre Insiderhandel und ist verboten.
Die "Stimmung" ist eine einfache Wort-Zählung in den Schlagzeilen (positiv/negativ), keine Garantie.
Bis die Schlagzeile hier ankommt, hat der Markt sie meist schon eingepreist: Die News helfen vor allem,
zu verstehen, was passiert, und Käufe in schlechte Nachrichten hinein zu vermeiden.
"""

import json
import os
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

import config

DATEI = "nachrichten.json"     # Zwischenspeicher, damit nicht jede Runde alles neu geladen wird
GUELTIG = timedelta(hours=1)    # so lange gelten geladene Schlagzeilen
ALTER_MAX = timedelta(days=2)   # ältere Schlagzeilen zählen nicht
PRO_WERT = 6                    # so viele Schlagzeilen pro Wert werden gemerkt
MARKT_SUCHEN = [("DAX Börse", "de"), ("stock market", "en")]

POSITIV = [
    "steigt", "steigen", "legt zu", "zieht an", "springt", "klettert", "rekord", "allzeithoch", "hebt prognose",
    "prognose erhöht", "übertrifft", "über erwartungen", "kaufempfehlung", "kursziel erhöht", "hochgestuft",
    "großauftrag", "auftrag", "übernahmeangebot", "aktienrückkauf", "dividende erhöht", "durchbruch", "rally",
    "erholt", "gewinnt", "starke zahlen", "rises", "jumps", "soars", "surges", "rallies", "record", "beats",
    "raises guidance", "raises outlook", "upgrade", "upgraded", "outperform", "buy rating", "price target raised",
    "strong demand", "wins contract", "buyback", "all-time high", "gains",
]
NEGATIV = [
    "fällt", "fallen", "sinkt", "verliert", "bricht ein", "einbruch", "absturz", "stürzt", "gewinnwarnung",
    "senkt prognose", "prognose gesenkt", "verfehlt", "unter erwartungen", "abgestuft", "herabgestuft",
    "kursziel gesenkt", "verkaufsempfehlung", "klage", "ermittlung", "razzia", "rückruf", "insolvenz", "pleite",
    "stellenabbau", "verlust", "schwächelt", "short", "minus", "falls", "drops", "plunges", "slumps", "tumbles", "sinks",
    "misses", "cuts guidance", "lowers outlook", "downgrade", "downgraded", "underperform", "sell rating",
    "price target cut", "lawsuit", "probe", "investigation", "recall", "layoffs", "bankruptcy", "warning",
]


def _laden() -> dict:
    if os.path.exists(DATEI):
        try:
            with open(DATEI, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            pass
    return {}


_speicher = _laden()


def speichern():
    with open(DATEI, "w", encoding="utf-8") as f:
        json.dump(_speicher, f, ensure_ascii=False)


def stimmung_titel(titel: str) -> int:
    """+1 positiv, -1 negativ, 0 neutral (einfache Wortsuche in der Schlagzeile)."""
    t = titel.lower()
    plus = sum(bool(re.search(r"\b" + re.escape(w), t)) for w in POSITIV)
    minus = sum(bool(re.search(r"\b" + re.escape(w), t)) for w in NEGATIV)
    return (plus > minus) - (minus > plus)


def _google(suche: str, sprache: str) -> list[dict]:
    land = {"de": "hl=de&gl=DE&ceid=DE:de", "en": "hl=en-US&gl=US&ceid=US:en"}[sprache]
    url = f"https://news.google.com/rss/search?q={urllib.parse.quote(suche)}+when:2d&{land}"
    anfrage = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(anfrage, timeout=15) as antwort:
        wurzel = ET.fromstring(antwort.read())
    jetzt = datetime.now(timezone.utc)
    ergebnis = []
    for item in wurzel.findall(".//item"):
        titel, quelle = item.findtext("title") or "", item.findtext("source") or ""
        if quelle and titel.endswith(" - " + quelle):
            titel = titel[: -len(quelle) - 3]
        try:
            zeit = parsedate_to_datetime(item.findtext("pubDate"))
        except (TypeError, ValueError):
            continue
        if jetzt - zeit > ALTER_MAX:
            continue
        ergebnis.append({"titel": titel.strip(), "quelle": quelle, "link": item.findtext("link") or "",
                         "zeit": zeit.isoformat(), "stimmung": stimmung_titel(titel)})
    return ergebnis


def _zusammenfassen(eintraege: list[dict]) -> list[dict]:
    """Neueste zuerst, doppelte Schlagzeilen raus, reine Kurs-Seiten ohne Aussage nach hinten."""
    gesehen, liste = set(), []
    for e in sorted(eintraege, key=lambda e: e["zeit"], reverse=True):
        schluessel = re.sub(r"\W+", "", e["titel"].lower())[:60]
        if schluessel in gesehen:
            continue
        gesehen.add(schluessel)
        liste.append(e)
    liste.sort(key=lambda e: e["stimmung"] == 0)  # mit Aussage zuerst, sonst nach Zeit (stabil sortiert)
    return liste[:PRO_WERT]


def suchbegriff(ticker: str) -> tuple[str, str]:
    name = config.WATCHLIST.get(ticker, ticker).split(" (")[0]
    if config.GRUPPE.get(ticker) == "Krypto":
        return f'"{name}" Kurs', "de"
    return f'"{name}" Aktie', "de"


def zu_wert(ticker: str) -> list[dict]:
    """Schlagzeilen der letzten 2 Tage zu einem Wert (aus dem Zwischenspeicher, wenn jünger als 1 Stunde)."""
    eintrag = _speicher.get(ticker)
    if eintrag and datetime.now(timezone.utc) - datetime.fromisoformat(eintrag["geladen"]) < GUELTIG:
        return eintrag["liste"]
    suche, sprache = suchbegriff(ticker)
    liste = _google(suche, sprache)
    if config.GRUPPE.get(ticker) == "US-Aktie":  # US-Werte: auch englische Schlagzeilen
        name = config.WATCHLIST.get(ticker, ticker).split(" (")[0]
        liste += _google(f'"{name}" stock', "en")
    liste = _zusammenfassen(liste)
    _speicher[ticker] = {"geladen": datetime.now(timezone.utc).isoformat(), "liste": liste}
    return liste


def markt() -> list[dict]:
    """Allgemeine Börsen-Schlagzeilen (DAX und US-Markt)."""
    eintrag = _speicher.get("_markt")
    if eintrag and datetime.now(timezone.utc) - datetime.fromisoformat(eintrag["geladen"]) < GUELTIG:
        return eintrag["liste"]
    liste = []
    for suche, sprache in MARKT_SUCHEN:
        liste += _google(suche, sprache)[:8]
    liste = _zusammenfassen(liste)
    _speicher["_markt"] = {"geladen": datetime.now(timezone.utc).isoformat(), "liste": liste}
    return liste


def stimmung(liste: list[dict]) -> int:
    """Summe der Stimmung aller Schlagzeilen: > 0 eher positiv, < 0 eher negativ."""
    return sum(e["stimmung"] for e in liste)


def kauf_erlaubt(ticker: str) -> bool:
    """Für den Motor "Turbo + News": nur kaufen, wenn die Schlagzeilen eher positiv sind.
    Ohne Schlagzeilen oder bei einem Fehler: nicht kaufen (lieber eine Chance verpassen als blind kaufen)."""
    try:
        return stimmung(zu_wert(ticker)) > 0
    except Exception as fehler:  # noqa: BLE001
        print(f"News für {ticker} nicht geladen: {fehler!r}")
        return False


def uebersicht(ticker_liste: list[str]) -> dict:
    """Für Webseite, Morgengruß und Lagebericht: News zu den gehaltenen Werten und Kandidaten, plus Markt."""
    werte = []
    for ticker in dict.fromkeys(ticker_liste):
        try:
            liste = zu_wert(ticker)
        except Exception as fehler:  # noqa: BLE001
            print(f"News für {ticker} nicht geladen: {fehler!r}")
            continue
        werte.append({"ticker": ticker, "name": config.WATCHLIST.get(ticker, ticker),
                      "stimmung": stimmung(liste), "schlagzeilen": liste})
    try:
        allgemein = markt()
    except Exception as fehler:  # noqa: BLE001
        print(f"Markt-News nicht geladen: {fehler!r}")
        allgemein = []
    speichern()
    return {"stand": datetime.now(timezone.utc).isoformat(), "werte": werte, "markt": allgemein}
