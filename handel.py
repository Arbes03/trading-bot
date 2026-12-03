"""Gemeinsame Handelslogik für Live-Bot und Backtest."""

import config
from depot import Depot
from strategie import Motor, kauf_signal, verkauf_grund


def uhrzeit(zeit) -> str:
    return zeit.strftime("%H:%M")


# Stimmung der Schlagzeilen zu einem Wert (int) oder None, wenn nicht verfügbar. Setzt die Cloud-Runde
# (nachrichten.py); lokal und im Rückblick-Test bleibt es aus, dann gelten die News-Regeln nicht.
news_stimmung = None
# Sperre vor Quartalszahlen: Funktion (ticker, zeit) -> Grund oder None. Setzt die Cloud-Runde (termine.py).
termin_sperre = None


def _stimmung(ticker: str) -> int | None:
    if news_stimmung is None:
        return None
    try:
        return news_stimmung(ticker)
    except Exception as fehler:  # noqa: BLE001
        print(f"News für {ticker}: {fehler!r}")
        return None


def kurz_vor_schluss(ticker: str, zeit) -> bool:
    """Kurz vor Börsenschluss keine neuen Aktien/ETFs: über Nacht kann der Bot nicht reagieren (Krypto läuft weiter)."""
    return bool(config.KEINE_KAEUFE_AB) and not config.rund_um_die_uhr(ticker)         and uhrzeit(zeit) >= config.KEINE_KAEUFE_AB


def kaeufe_erlaubt(zeit, depotwert: float, tagesstart: float, motor: Motor) -> bool:
    """Neue Käufe nur zu ruhigen Zeiten und solange das Tagesverlust-Limit nicht erreicht ist."""
    if uhrzeit(zeit) < config.KEINE_KAEUFE_VOR:
        return False
    if motor.nichts_ueber_nacht and uhrzeit(zeit) >= config.ALLES_VERKAUFEN_AB:
        return False
    return depotwert > tagesstart * (1 - config.TAGES_VERLUST_LIMIT)


def notbremse_pruefen(depot: Depot, kurse: dict[str, float], zeit,
                      handelbare_kurse: dict[str, float] | None = None) -> str | None:
    """Fällt das Depot zu weit unter das Startkapital: alles verkaufen und pausieren.

    `kurse` bewertet das Depot, verkauft wird nur, was gerade handelbar ist (`handelbare_kurse`,
    Standard: alle). Der Rest wird bei der nächsten Gelegenheit verkauft.
    Gibt eine Meldung zurück, wenn die Notbremse gerade ausgelöst wurde.
    """
    grenze = depot.notbremse_grenze()
    if grenze is None or depot.pausiert:
        return None
    wert = depot.gesamtwert(kurse)
    if wert > grenze:
        return None
    bezug = "vom Wert bei der letzten Freigabe" if depot.notbremse_basis else "vom Startkapital"
    alles_verkaufen(depot, kurse if handelbare_kurse is None else handelbare_kurse, zeit, "Notbremse", "notbremse",
                    f"Depot bei {wert:,.2f} EUR, unter der Grenze von {grenze:,.2f} EUR "
                    f"(-{config.NOTBREMSE_AB:.0%} {bezug})")
    return f"NOTBREMSE: alles verkauft, Bot pausiert. {depot.pausiert['grund']}"


def wunsch_verkauf_pruefen(depot: Depot, kurse: dict[str, float], zeit) -> str | None:
    """Ein angeforderter Komplett-Verkauf (per Telegram oder Rest der Notbremse) wird jetzt ausgeführt,
    soweit die Werte gerade handelbar sind."""
    if not depot.verkauf_angefordert or not any(t in kurse for t in depot.positionen):
        return None
    vorher = depot.pausiert  # Notbremse bleibt Notbremse, auch wenn der Rest erst später verkauft wird
    alles_verkaufen(depot, kurse, zeit, "Notbremse" if vorher and vorher.get("art") == "notbremse" else "Auf deinen Wunsch",
                    (vorher or {}).get("art", "wunsch"), (vorher or {}).get("grund", "Du hast alles verkaufen lassen"))
    rest = f", {len(depot.positionen)} Wert(e) folgen zur Börsenöffnung" if depot.positionen else ""
    return f"VERKAUF AUF WUNSCH: alles verkauft{rest}, Bot pausiert. Depot: {depot.gesamtwert(kurse):,.2f} EUR"


def alles_verkaufen(depot: Depot, kurse: dict[str, float], zeit, grund: str, art: str, beschreibung: str):
    """Verkauft alle gerade handelbaren Positionen und pausiert den Bot (bis zur Freigabe).

    Was gerade nicht handelbar ist (z. B. Aktien nachts, wenn nur Krypto läuft), wird vorgemerkt
    und bei der nächsten Gelegenheit verkauft.
    """
    for ticker in list(depot.positionen):
        if ticker in kurse:
            depot.verkaufen(ticker, kurse[ticker], zeit, grund)
    depot.pausiert = {"seit": str(zeit)[:16], "grund": beschreibung, "art": art}
    depot.verkauf_angefordert = str(zeit)[:16] if depot.positionen else None


def ticker_pruefen(depot: Depot, motor: Motor, ticker: str, letzte: dict, vorletzte: dict,
                   kurs: float, zeit, darf_kaufen: bool, depotwert: float,
                   kurse: dict[str, float] | None = None) -> str | None:
    """Prüft eine Aktie und handelt, falls nötig. Gibt eine Meldung zurück, wenn gehandelt wurde."""
    name = config.WATCHLIST.get(ticker, ticker)

    if ticker in depot.positionen:
        if motor.nichts_ueber_nacht and uhrzeit(zeit) >= config.ALLES_VERKAUFEN_AB:
            grund = "Börsenschluss naht"
        elif depot.positionen[ticker].get("motor") != motor.name \
                and len(depot.positionen) >= motor.positionen_hoechstens:
            # Nach einem Motorwechsel: Positionen des alten Motors blockieren die Plätze des neuen
            grund = f"Platz frei für Motor {motor.titel}"
        else:
            grund = verkauf_grund(kurs, letzte, vorletzte, depot.positionen[ticker], motor)
        if not grund and motor.news_verkauf is not None:
            s = _stimmung(ticker)
            if s is not None and s <= motor.news_verkauf:
                grund = f"Schlechte Nachrichten (Stimmung {s:+d})"
        if grund:
            stueck = depot.positionen[ticker]["stueck"]
            gewinn = depot.verkaufen(ticker, kurs, zeit, grund)
            return f"VERKAUF {stueck:g} x {name} zu {kurs:.2f} EUR | {gewinn:+.2f} EUR | {grund}"
        depot.hoechstkurs_aktualisieren(ticker, kurs)

    elif darf_kaufen and not kurz_vor_schluss(ticker, zeit) and depot.darf_kaufen(ticker, zeit, motor):
        grund = kauf_signal(letzte, vorletzte, motor)
        if not grund:
            return None
        if termin_sperre is not None:
            try:
                if termin_sperre(ticker, zeit):
                    return None
            except Exception as fehler:  # noqa: BLE001
                print(f"Quartalszahlen-Prüfung für {ticker}: {fehler!r}")
        if motor.news_min is not None and news_stimmung is not None:
            # Nachrichten nur prüfen, wenn auch ein Platz frei ist (spart Abfragen)
            if len(depot.positionen) >= motor.positionen_hoechstens and not motor.tauschen:
                return None
            s = _stimmung(ticker)
            if s is None or s < motor.news_min:
                return None
            grund += f", Nachrichten positiv ({s:+d})"
        meldungen = []
        # Alle Plätze voll: schwächste Position tauschen, aber nur wenn sie nach Gebühren im Plus ist
        if motor.tauschen and kurse is not None and len(depot.positionen) >= motor.positionen_hoechstens:
            tausch = schwaechste_im_plus(depot, kurse)
            if tausch:
                stueck = depot.positionen[tausch]["stueck"]
                gewinn = depot.verkaufen(tausch, kurse[tausch], zeit, f"Getauscht gegen {name}")
                meldungen.append(f"VERKAUF {stueck:g} x {config.WATCHLIST.get(tausch, tausch)} zu "
                                 f"{kurse[tausch]:.2f} EUR | {gewinn:+.2f} EUR | Getauscht gegen {name}")
        if depot.kaufen(ticker, kurs, zeit, grund, depotwert, motor):
            stueck = depot.positionen[ticker]["stueck"]
            meldungen.append(f"KAUF    {stueck:g} x {name} zu {kurs:.2f} EUR | {grund}")
        return "\n".join(meldungen) or None
    return None


def schwaechste_im_plus(depot: Depot, kurse: dict[str, float]) -> str | None:
    """Die Position mit dem kleinsten Gewinn, die nach Spread und Gebühr trotzdem im Plus wäre."""
    kandidaten = {}
    for ticker, pos in depot.positionen.items():
        if ticker not in kurse:
            continue
        erloes = pos["stueck"] * kurse[ticker] * (1 - config.SPREAD / 2) - config.GEBUEHR_PRO_ORDER
        rendite = erloes / pos["kosten"] - 1
        if rendite > 0:
            kandidaten[ticker] = rendite
    return min(kandidaten, key=kandidaten.get) if kandidaten else None
