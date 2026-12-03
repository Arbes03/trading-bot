"""Die Handelsregeln: wann kaufen, wann verkaufen. Jeder Motor hat seine eigenen Zahlen (config.MOTOREN)."""

import os
from dataclasses import dataclass

import config


GEWINNSCHUTZ_PUFFER = 0.005  # +0,5 % über Kaufpreis: deckt Verkaufsgebühr und Spread


@dataclass(frozen=True)
class Motor:
    name: str
    titel: str
    beschreibung: str
    intervall: str
    zeitraum_live: str
    zeitraum_backtest: str
    pruef_abstand: int
    ema_kurz: int
    ema_lang: int
    trend_ema: int | None
    rsi_min_kauf: float
    rsi_max_kauf: float
    stop_loss: float
    take_profit: float
    trailing_stop: float
    verkauf_bei_trendwende: bool
    verkauf_unter_trend: bool
    nichts_ueber_nacht: bool
    sperre_stunden: float
    max_kaeufe_pro_tag: int
    einstieg: str = "kreuz"            # "kreuz" = EMA-Kreuz abwarten, "momentum" = stärkste Werte kaufen
    momentum_kerzen: int = 0           # über wie viele Kerzen der Anstieg gemessen wird
    momentum_min: float = 0.0          # Mindestanstieg für einen Kauf
    max_anteil: float | None = None    # None = Wert aus config.MAX_ANTEIL_PRO_POSITION
    max_positionen: int | None = None  # None = Wert aus config.MAX_POSITIONEN
    gewinnschutz_ab: float | None = None  # liegt eine Aktie so weit im Plus, wird der Stop auf den Kaufpreis gezogen
    tauschen: bool = False             # Plätze voll + starker Kandidat: schwächste Position (nur im Plus) tauschen
    # Gewinn-Prüfung vor dem Kauf: Wie ist es bei genau diesem Wert früher weitergegangen, wenn dasselbe
    # Kaufsignal kam? Gekauft wird nur, wenn das im Schnitt deutlich Gewinn gebracht hat.
    pruefung_horizont: int = 0         # nach so vielen Kerzen wird nachgeschaut (0 = Prüfung aus)
    pruefung_fenster: int = 400        # so viele Kerzen Vergangenheit zählen (ca. 60 Tage bei Aktien)
    pruefung_min_signale: int = 10     # so oft muss das Signal früher schon gekommen sein
    pruefung_min_erwartung: float = 0.02  # durchschnittlicher Anstieg danach mindestens (+2 %)
    pruefung_min_quote: float = 0.55   # Anteil der Fälle, in denen es danach höher stand
    # Nachrichten (nur öffentliche Schlagzeilen, siehe nachrichten.py). Wirken nur live in der Cloud,
    # im Rückblick-Test gibt es keine alten Schlagzeilen: dort handelt der Motor ohne diese Regeln.
    news_min: int | None = None        # Kauf nur, wenn die Stimmung der Schlagzeilen mindestens so hoch ist
    news_verkauf: int | None = None    # gehaltenen Wert verkaufen, wenn die Stimmung so tief oder tiefer fällt
    alle_werte: bool = False           # zusätzlich die Radar-Werte (config.RADAR_WERTE) handeln

    @property
    def anteil_pro_position(self) -> float:
        return self.max_anteil or config.MAX_ANTEIL_PRO_POSITION

    @property
    def positionen_hoechstens(self) -> int:
        return self.max_positionen or config.MAX_POSITIONEN

    @property
    def aufwaermen(self) -> int:
        """So viele Kerzen braucht der Motor, bevor seine Durchschnitte aussagekräftig sind."""
        return max(self.ema_lang, self.trend_ema or 0, self.momentum_kerzen)

    @property
    def kerzen_minuten(self) -> int:
        zahl, einheit = int(self.intervall[:-1]), self.intervall[-1]
        return zahl * {"m": 1, "h": 60, "d": 1440}[einheit]


def motor_laden(name: str) -> Motor:
    return Motor(name=name, **config.MOTOREN[name])


def aktiver_motor() -> Motor:
    """Der auf der Webseite gewählte Motor, sonst der Standard aus config.py."""
    name = config.STANDARD_MOTOR
    if os.path.exists(config.MOTOR_DATEI):
        with open(config.MOTOR_DATEI, encoding="utf-8") as f:
            gewaehlt = f.read().strip()
        if gewaehlt in config.MOTOREN:
            name = gewaehlt
    return motor_laden(name)


def motor_waehlen(name: str):
    with open(config.MOTOR_DATEI, "w", encoding="utf-8") as f:
        f.write(name)


def indikatoren_berechnen(kerzen: list[dict], motor: Motor) -> list[dict]:
    """Fügt jeder Kerze Durchschnitte (EMA) und RSI hinzu."""
    a_kurz = 2 / (motor.ema_kurz + 1)
    a_lang = 2 / (motor.ema_lang + 1)
    a_trend = 2 / (motor.trend_ema + 1) if motor.trend_ema else None
    a_rsi = 1 / config.RSI_PERIODE
    ema_kurz = ema_lang = ema_trend = None
    avg_gewinn = avg_verlust = 0.0
    vorher = None

    n = motor.momentum_kerzen
    for i, k in enumerate(kerzen):
        c = k["close"]
        k["momentum"] = c / kerzen[i - n]["close"] - 1 if n and i >= n else None
        ema_kurz = c if ema_kurz is None else a_kurz * c + (1 - a_kurz) * ema_kurz
        ema_lang = c if ema_lang is None else a_lang * c + (1 - a_lang) * ema_lang
        if a_trend:
            ema_trend = c if ema_trend is None else a_trend * c + (1 - a_trend) * ema_trend
        if vorher is not None:
            diff = c - vorher
            avg_gewinn = a_rsi * max(diff, 0) + (1 - a_rsi) * avg_gewinn
            avg_verlust = a_rsi * max(-diff, 0) + (1 - a_rsi) * avg_verlust
        k["ema_kurz"] = ema_kurz
        k["ema_lang"] = ema_lang
        k["ema_trend"] = ema_trend
        k["rsi"] = 100.0 if avg_verlust == 0 else 100 - 100 / (1 + avg_gewinn / avg_verlust)
        vorher = c
    if motor.pruefung_horizont:
        erfahrung_berechnen(kerzen, motor)
    return kerzen


def momentum_bedingung(k: dict, motor: Motor) -> bool:
    """Die Kaufbedingung des Momentum-Einstiegs (ohne Gewinn-Prüfung)."""
    if k["momentum"] is None or k["momentum"] < motor.momentum_min:
        return False
    if k["ema_kurz"] <= k["ema_lang"] or k["rsi"] >= motor.rsi_max_kauf:
        return False
    return not (motor.trend_ema and k["close"] <= k["ema_trend"])


def erfahrung_berechnen(kerzen: list[dict], motor: Motor):
    """Schreibt an jede Kerze, wie es FRÜHER nach demselben Kaufsignal weiterging.

    Es zählen nur Fälle, deren Ausgang zu diesem Zeitpunkt schon feststand (kein Blick in die Zukunft).
    Ergebnis: erfahrung_anzahl, erfahrung_schnitt (mittlerer Anstieg danach), erfahrung_quote (Anteil im Plus).
    """
    h, fenster = motor.pruefung_horizont, motor.pruefung_fenster
    faelle: list[tuple[int, float]] = []  # (Kerze des Signals, Anstieg danach)
    signal = [False] * len(kerzen)
    summe, treffer, erster = 0.0, 0, 0
    for i, k in enumerate(kerzen):
        signal[i] = momentum_bedingung(k, motor)
        j = i - h
        if j >= 0 and signal[j]:  # Ausgang des Signals von vor h Kerzen steht jetzt fest
            ergebnis = k["close"] / kerzen[j]["close"] - 1
            faelle.append((j, ergebnis))
            summe += ergebnis
            treffer += ergebnis > 0
        while erster < len(faelle) and faelle[erster][0] < i - fenster:  # zu alte Fälle vergessen
            summe -= faelle[erster][1]
            treffer -= faelle[erster][1] > 0
            erster += 1
        anzahl = len(faelle) - erster
        k["erfahrung_anzahl"] = anzahl
        k["erfahrung_schnitt"] = summe / anzahl if anzahl else None
        k["erfahrung_quote"] = treffer / anzahl if anzahl else None


def kauf_signal(letzte: dict, vorletzte: dict, motor: Motor) -> str | None:
    """Kaufen, wenn der schnelle Durchschnitt den langsamen nach oben kreuzt (plus Filter des Motors)."""
    if motor.einstieg == "momentum":
        return momentum_signal(letzte, motor)
    kreuzt_hoch = (vorletzte["ema_kurz"] <= vorletzte["ema_lang"]
                   and letzte["ema_kurz"] > letzte["ema_lang"])
    if not kreuzt_hoch:
        return None
    if not motor.rsi_min_kauf <= letzte["rsi"] < motor.rsi_max_kauf:
        return None
    if motor.trend_ema and not (letzte["close"] > letzte["ema_trend"]
                                and letzte["ema_lang"] > letzte["ema_trend"]):
        return None
    return f"Aufwärtstrend (EMA-Kreuz, RSI {letzte['rsi']:.0f})"


def momentum_signal(letzte: dict, motor: Motor) -> str | None:
    """Kaufen, wenn die Aktie in den letzten Tagen stark gestiegen ist und der Trend intakt ist."""
    if not momentum_bedingung(letzte, motor):
        return None
    momentum = letzte["momentum"]
    tage = max(1, round(motor.momentum_kerzen / 9))
    if not motor.pruefung_horizont:
        return f"Starker Anstieg ({momentum:+.1%} in ca. {tage} Tagen, RSI {letzte['rsi']:.0f})"
    anzahl, schnitt, quote = (letzte.get("erfahrung_anzahl", 0), letzte.get("erfahrung_schnitt"),
                              letzte.get("erfahrung_quote"))
    if anzahl < motor.pruefung_min_signale or schnitt is None \
            or schnitt < motor.pruefung_min_erwartung or quote < motor.pruefung_min_quote:
        return None
    return (f"Starker Anstieg ({momentum:+.1%} in ca. {tage} Tagen). Gewinn-Prüfung: früher {anzahl}x "
            f"dasselbe Signal, danach im Schnitt {schnitt:+.1%}, {quote:.0%} im Plus")


def reihenfolge(kandidaten: dict[str, dict], positionen: dict, motor: Motor) -> list[str]:
    """Erst gehaltene Werte (Verkäufe zuerst), dann beim Momentum-Motor die stärksten Werte zuerst."""
    gehalten = [t for t in kandidaten if t in positionen]
    rest = [t for t in kandidaten if t not in positionen]
    if motor.einstieg == "momentum" and motor.pruefung_horizont:
        # Mit Gewinn-Prüfung: der Wert mit der besten Erfahrung zuerst
        rest.sort(key=lambda t: kandidaten[t].get("erfahrung_schnitt") or -1, reverse=True)
    elif motor.einstieg == "momentum":
        rest.sort(key=lambda t: kandidaten[t]["momentum"] if kandidaten[t]["momentum"] is not None else -1,
                  reverse=True)
    return gehalten + rest


def verkauf_grund(kurs: float, letzte: dict, vorletzte: dict, position: dict,
                  motor: Motor) -> str | None:
    """Gibt einen Grund zurück, falls die Position verkauft werden soll."""
    einstand = position["einstandskurs"]
    hoch = max(position["hoechstkurs"], kurs)
    ergebnis = f"{kurs / einstand - 1:+.2%}"

    if kurs <= einstand * (1 - motor.stop_loss):
        return f"Stop-Loss ({ergebnis})"
    # Gewinnschutz: war die Aktie schon deutlich im Plus, wird sie spätestens knapp über dem Kaufpreis verkauft,
    # damit aus einem Gewinn kein Verlust mehr wird (die Spanne deckt Gebühr und Spread)
    if motor.gewinnschutz_ab and hoch >= einstand * (1 + motor.gewinnschutz_ab) \
            and kurs <= einstand * (1 + GEWINNSCHUTZ_PUFFER):
        return f"Gewinnschutz ({ergebnis})"
    if kurs >= einstand * (1 + motor.take_profit):
        return f"Gewinnmitnahme ({ergebnis})"
    if hoch > einstand and kurs <= hoch * (1 - motor.trailing_stop):
        return f"Trailing-Stop ({ergebnis})"
    if (motor.verkauf_bei_trendwende
            and vorletzte["ema_kurz"] >= vorletzte["ema_lang"]
            and letzte["ema_kurz"] < letzte["ema_lang"]):
        return f"Trend dreht nach unten ({ergebnis})"
    if motor.verkauf_unter_trend and motor.trend_ema and letzte["close"] < letzte["ema_trend"]:
        return f"Langer Trend gebrochen ({ergebnis})"
    return None
