"""Termine der Quartalszahlen (Finnhub, kostenloser Zugang mit eigenem Schlüssel).

Kurz vor Quartalszahlen springen Aktien über Nacht oft stark, nach oben wie nach unten (siehe Broadcom im
November). Deshalb kauft der Bot keine Aktie, deren Zahlen in den nächsten KEINE_KAEUFE_VOR_ZAHLEN_TAGE Tagen kommen.

Den Schlüssel legst du bei GitHub als Geheimnis FINNHUB_KEY an (siehe ANLEITUNG.md). Ohne Schlüssel ist die
Sperre einfach aus, der Bot läuft normal weiter. Finnhub kennt vor allem US-Kürzel: Die deutschen Börsenkürzel
werden unten auf das US-Kürzel bzw. das US-Zertifikat (ADR) übersetzt. Werte ohne Übersetzung haben keine Sperre.
"""

import json
import os
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta

import config

DATEI = "termine.json"   # Zwischenspeicher: einmal pro Tag laden reicht
VORSCHAU_TAGE = 21
_fehler_am: date | None = None  # nach einem Fehler heute nicht noch einmal anfragen

# Deutsches Börsenkürzel -> Kürzel bei Finnhub (US-Aktie bzw. US-Zertifikat eines DAX-Konzerns)
US_KUERZEL = {
    "NVD.DE": "NVDA", "APC.DE": "AAPL", "MSF.DE": "MSFT", "TL0.DE": "TSLA", "AMZ.DE": "AMZN", "ABEA.DE": "GOOGL",
    "FB2A.DE": "META", "AMD.DE": "AMD", "NFC.DE": "NFLX", "1YD.DE": "AVGO", "PTX.DE": "PLTR", "INL.DE": "INTC",
    "ORC.DE": "ORCL", "1QZ.DE": "COIN", "FOO.DE": "CRM", "UT8.DE": "UBER", "QCI.DE": "QCOM", "MTE.DE": "MU",
    "SAP.DE": "SAP", "DBK.DE": "DB", "SIE.DE": "SIEGY", "ALV.DE": "ALIZY", "BAS.DE": "BASFY", "BAYN.DE": "BAYRY",
    "BMW.DE": "BMWYY", "MBG.DE": "MBGYY", "VOW3.DE": "VWAGY", "DTE.DE": "DTEGY", "IFX.DE": "IFNNY",
    "ADS.DE": "ADDYY", "DHL.DE": "DHLGY", "EOAN.DE": "EONGY", "RWE.DE": "RWEOY", "MUV2.DE": "MURGY",
    "AIR.DE": "EADSY", "ENR.DE": "SMNEY", "FRE.DE": "FSNUY", "FME.DE": "FMS", "HEN3.DE": "HENKY",
    "MRK.DE": "MKKGY", "CON.DE": "CTTAY", "QIA.DE": "QGEN", "ZAL.DE": "ZLNDY", "SHL.DE": "SMMNY",
    "RHM.DE": "RNMBY", "DB1.DE": "DBOEY", "CBK.DE": "CRZBY", "BEI.DE": "BDRFY", "HNR1.DE": "HVRRY",
    "MTX.DE": "MTUAY", "HEI.DE": "HDELY", "VNA.DE": "VONOY", "SY1.DE": "SYIEY", "DTG.DE": "DTRUY",
}


def schluessel() -> str:
    return "".join(os.environ.get("FINNHUB_KEY", "").split())


def eingerichtet() -> bool:
    return bool(schluessel())


def _laden() -> dict:
    if os.path.exists(DATEI):
        try:
            with open(DATEI, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            pass
    return {}


def kalender(heute: date) -> dict[str, str]:
    """Finnhub-Kürzel -> nächster Zahlentermin (JJJJ-MM-TT). Einmal pro Tag geladen, sonst aus dem Speicher."""
    gespeichert = _laden()
    if gespeichert.get("geladen") == heute.isoformat():
        return gespeichert.get("termine", {})
    global _fehler_am
    if not eingerichtet() or _fehler_am == heute:
        return gespeichert.get("termine", {})  # notfalls die Termine vom letzten Mal
    gesucht = set(US_KUERZEL.values())
    url = ("https://finnhub.io/api/v1/calendar/earnings?" + urllib.parse.urlencode({
        "from": heute.isoformat(), "to": (heute + timedelta(days=VORSCHAU_TAGE)).isoformat(), "token": schluessel()}))
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "trading-bot"}), timeout=30) as a:
            eintraege = json.load(a).get("earningsCalendar") or []
    except Exception as fehler:  # noqa: BLE001  (Schlüssel falsch, Finnhub nicht erreichbar ...)
        _fehler_am = heute
        print(f"Quartalszahlen-Termine nicht geladen: {type(fehler).__name__}")  # ohne URL: die enthält den Schlüssel
        return gespeichert.get("termine", {})
    termine: dict[str, str] = {}
    for e in eintraege:
        kuerzel, tag = e.get("symbol"), e.get("date")
        if kuerzel in gesucht and tag and (kuerzel not in termine or tag < termine[kuerzel]):
            termine[kuerzel] = tag
    with open(DATEI, "w", encoding="utf-8") as f:
        json.dump({"geladen": heute.isoformat(), "termine": termine}, f, indent=1)
    print(f"Quartalszahlen-Termine geladen: {len(termine)} Werte in den nächsten {VORSCHAU_TAGE} Tagen")
    return termine


def naechster_termin(ticker: str, heute: date) -> str | None:
    kuerzel = US_KUERZEL.get(ticker)
    return kalender(heute).get(kuerzel) if kuerzel else None


def kauf_gesperrt(ticker: str, zeit: datetime) -> str | None:
    """Gibt den Grund zurück, wenn der Wert wegen bald kommender Quartalszahlen nicht gekauft werden soll."""
    tage = config.KEINE_KAEUFE_VOR_ZAHLEN_TAGE
    if not tage:
        return None
    termin = naechster_termin(ticker, zeit.date())
    if not termin:
        return None
    abstand = (date.fromisoformat(termin) - zeit.date()).days
    if 0 <= abstand <= tage:
        return f"Quartalszahlen am {date.fromisoformat(termin):%d.%m.}"
    return None
