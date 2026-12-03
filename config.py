# Einstellungen für den Demo-Trading-Bot.
# Hier kannst du alles anpassen, ohne den restlichen Code anzufassen.

# --- Spielgeld ---
STARTKAPITAL = 500.00  # Euro (Neustart am 07.11.2026, vorher 10.000 EUR)

# --- Was beobachtet wird (Yahoo-Finance-Kürzel, ".DE" = Xetra) ---
# Neutrale Auswahl: alle DAX-Werte plus große Index-ETFs. Keine Empfehlung.
# Werte entfernen = Zeile löschen, hinzufügen = Zeile mit Kürzel von finance.yahoo.com.

# Die 40 DAX-Unternehmen (Stand Juni 2026: Hochtief neu, Porsche SE raus)
DAX_AKTIEN = {
    "ADS.DE": "Adidas",
    "AIR.DE": "Airbus",
    "ALV.DE": "Allianz",
    "BAS.DE": "BASF",
    "BAYN.DE": "Bayer",
    "BEI.DE": "Beiersdorf",
    "BMW.DE": "BMW",
    "BNR.DE": "Brenntag",
    "CBK.DE": "Commerzbank",
    "CON.DE": "Continental",
    "DTG.DE": "Daimler Truck",
    "DBK.DE": "Deutsche Bank",
    "DB1.DE": "Deutsche Börse",
    "DHL.DE": "DHL Group",
    "DTE.DE": "Deutsche Telekom",
    "EOAN.DE": "E.ON",
    "FRE.DE": "Fresenius",
    "FME.DE": "Fresenius Medical Care",
    "G1A.DE": "GEA Group",
    "HNR1.DE": "Hannover Rück",
    "HEI.DE": "Heidelberg Materials",
    "HEN3.DE": "Henkel",
    "HOT.DE": "Hochtief",
    "IFX.DE": "Infineon",
    "MBG.DE": "Mercedes-Benz",
    "MRK.DE": "Merck",
    "MTX.DE": "MTU Aero Engines",
    "MUV2.DE": "Münchener Rück",
    "QIA.DE": "Qiagen",
    "RHM.DE": "Rheinmetall",
    "RWE.DE": "RWE",
    "SAP.DE": "SAP",
    "G24.DE": "Scout24",
    "SIE.DE": "Siemens",
    "ENR.DE": "Siemens Energy",
    "SHL.DE": "Siemens Healthineers",
    "SY1.DE": "Symrise",
    "VOW3.DE": "Volkswagen",
    "VNA.DE": "Vonovia",
    "ZAL.DE": "Zalando",
}

# Große, breit gestreute Index-ETFs
ETFS = {
    "EUNL.DE": "iShares MSCI World",
    "VWCE.DE": "Vanguard FTSE All-World",
    "SXR8.DE": "iShares S&P 500",
    "SXRV.DE": "iShares Nasdaq 100",
    "EXS1.DE": "iShares DAX",
    "SXRT.DE": "iShares Euro Stoxx 50",
    "EXSA.DE": "iShares Stoxx Europe 600",
    "IS3N.DE": "iShares MSCI Schwellenländer",
}

# Große US-Technologie-Aktien, gehandelt über Xetra in Euro (gleiche Handelszeiten wie DAX)
US_TECH = {
    "NVD.DE": "Nvidia",
    "APC.DE": "Apple",
    "MSF.DE": "Microsoft",
    "TL0.DE": "Tesla",
    "AMZ.DE": "Amazon",
    "ABEA.DE": "Alphabet (Google)",
    "FB2A.DE": "Meta (Facebook)",
    "AMD.DE": "AMD",
    # Seit 15.11.2026 dabei: im 2-Wochen-Test mit Turbo 53 % statt 47 % der Fenster im Plus, im Schnitt +1,4 % statt +0,3 %.
    # Vorsicht: Die Auswahl ist im Nachhinein getroffen (z. B. Palantir ist bekanntlich stark gestiegen), das schönt den Test.
    "NFC.DE": "Netflix",
    "1YD.DE": "Broadcom",
    "PTX.DE": "Palantir",
    "INL.DE": "Intel",
    "ORC.DE": "Oracle",
    "1QZ.DE": "Coinbase",
    "FOO.DE": "Salesforce",
    "UT8.DE": "Uber",
    "QCI.DE": "Qualcomm",
    "MTE.DE": "Micron",
}

# Kryptowährungen: werden rund um die Uhr gehandelt, auch nachts und am Wochenende. Sehr starke Schwankungen.
# Im Backtest (2 Jahre, Nov. 2026) brachte "DAX + ETFs + US-Tech + Krypto" +18,9 % statt -5,2 % (nur DAX + ETFs).
KRYPTO = {
    "BTC-EUR": "Bitcoin",
    "ETH-EUR": "Ethereum",
    "SOL-EUR": "Solana",
    "XRP-EUR": "XRP",
}

# Rohstoffe: laufen oft anders als Aktien (Gold steigt häufig, wenn Aktien fallen)
# Im Backtest (Nov. 2026) hat Gold das Ergebnis verschlechtert (2 Jahre: -1,5 % statt +2,1 %), daher aus.
ROHSTOFFE_HANDELN = False
ROHSTOFFE = {
    "4GLD.DE": "Xetra-Gold",
}

WATCHLIST = {**DAX_AKTIEN, **US_TECH, **ETFS, **KRYPTO, **(ROHSTOFFE if ROHSTOFFE_HANDELN else {})}
GRUPPE = {**{t: "Aktie" for t in DAX_AKTIEN}, **{t: "US-Aktie" for t in US_TECH}, **{t: "ETF" for t in ETFS},
          **{t: "Krypto" for t in KRYPTO}, **{t: "Rohstoff" for t in ROHSTOFFE}}


# Zusätzliche Werte NUR für den Radar-Motor (Schatten-Depot im Live-Vergleich), nicht für den echten Bot.
# Im Rückblick-Test (Nov. 2026) machten diese Gruppen Turbo eher schlechter; der Radar-Motor prüft live, ob sich das
# mit Nachrichten ändert. Gehebelte ETFs bewegen sich doppelt bis dreifach so stark wie ihr Index: sehr riskant.
RADAR_US = {
    "ADB.DE": "Adobe", "CIS.DE": "Cisco", "CTO.DE": "Costco", "PEP.DE": "PepsiCo", "ITU.DE": "Intuit",
    "AP2.DE": "Applied Materials", "TII.DE": "Texas Instruments", "PCE1.DE": "Booking", "KLA.DE": "KLA",
    "2PP.DE": "PayPal", "45C.DE": "CrowdStrike", "MLB1.DE": "MercadoLibre", "LLY.DE": "Eli Lilly",
    "CMC.DE": "JPMorgan", "3V64.DE": "Visa", "M4I.DE": "Mastercard", "WMT.DE": "Walmart", "ASME.DE": "ASML",
    "AMG.DE": "Amgen", "SOBA.DE": "AT&T", "BCO.DE": "Boeing", "UNH.DE": "UnitedHealth",
}
RADAR_ETFS = {
    "VVSM.DE": "VanEck Halbleiter-ETF", "DFEN.DE": "VanEck Rüstungs-ETF", "IQQH.DE": "iShares Saubere Energie",
    "IS0E.DE": "iShares Goldminen", "QDVE.DE": "iShares S&P 500 IT", "QDVF.DE": "iShares S&P 500 Energie",
    "URNU.DE": "Global X Uran", "2B76.DE": "iShares Robotik", "XDWF.DE": "Xtrackers Welt-Finanzen",
    "QDVG.DE": "iShares S&P 500 Gesundheit", "EXV1.DE": "iShares Europa Banken",
}
RADAR_ROHSTOFFE = {"4GLD.DE": "Xetra-Gold", "XAD6.DE": "Xtrackers Silber", "XAD3.DE": "Xtrackers Platin"}
RADAR_HEBEL = {
    "LQQ.PA": "Nasdaq-100 2x Hebel", "CL2.PA": "MSCI USA 2x Hebel", "DBPD.DE": "DAX 2x Hebel (Xtrackers)",
    "LVD.PA": "DAX 2x Hebel (Amundi)", "QQQ3.MI": "Nasdaq-100 3x Hebel",
}
RADAR_WERTE = {t: n for g in (RADAR_US, RADAR_ETFS, RADAR_ROHSTOFFE, RADAR_HEBEL) for t, n in g.items()
               if t not in WATCHLIST}
GRUPPE.update({**{t: "US-Aktie" for t in RADAR_US}, **{t: "ETF" for t in RADAR_ETFS},
               **{t: "Rohstoff" for t in RADAR_ROHSTOFFE}, **{t: "Hebel-ETF" for t in RADAR_HEBEL}})


def name(ticker: str) -> str:
    """Anzeigename eines Werts, auch für die Radar-Werte."""
    return WATCHLIST.get(ticker) or RADAR_WERTE.get(ticker) or ROHSTOFFE.get(ticker) or ticker


# Vergleich "einfach halten": Was wäre das Startkapital wert, wenn man es am Start in diesen ETF gesteckt hätte?
VERGLEICH_ETF = "EUNL.DE"  # iShares MSCI World


def rund_um_die_uhr(ticker: str) -> bool:
    """Krypto wird immer gehandelt, alles andere nur zur Xetra-Zeit."""
    return GRUPPE.get(ticker) == "Krypto"

# Bruchstücke von Aktien/ETFs erlauben (bieten viele Broker an). Wichtig bei kleinem Startkapital,
# sonst kann der Bot teure Aktien (z. B. Allianz ~430 EUR) gar nicht kaufen. Krypto immer in Bruchteilen.
BRUCHSTUECKE = True

# --- Kosten (realistisch simuliert) ---
GEBUEHR_PRO_ORDER = 1.00  # Euro pro Kauf bzw. Verkauf
SPREAD = 0.0005           # 0,05 % Unterschied zwischen Kauf- und Verkaufskurs

# --- Risiko ---
MAX_ANTEIL_PRO_POSITION = 0.20  # höchstens 20 % des Depotwerts pro Aktie
MAX_POSITIONEN = 5
TAGES_VERLUST_LIMIT = 0.03      # ab -3 % an einem Tag: keine neuen Käufe mehr
GEWINNE_SICHERN = True          # Gewinne aus Verkäufen aufs Gewinnkonto legen, nie wieder investieren
NOTBREMSE_AB = 0.05             # Depot 5 % unter Startkapital: alles verkaufen und pausieren (None = aus).
                                # Nach /weiter zählt der Depotwert bei der Freigabe statt des Startkapitals.
NOTBREMSE_BODEN = 0.15          # Untergrenze: unter 85 % vom Startkapital (425 €) ist Schluss, /weiter hilft dann nicht mehr

# --- Strategie-Motoren ---
# Der Bot handelt mit einem Motor. Umschalten geht auf der Webseite (Strategie & Einstellungen).
STANDARD_MOTOR = "vorsichtig"

MOTOREN = {
    "vorsichtig": dict(
        titel="Vorsichtig",
        beschreibung="Stundenkerzen, kauft nur in längeren Aufwärtstrends, hält auch über Nacht, wenige Trades.",
        intervall="1h",              # Kerzen-Größe
        zeitraum_live="60d",         # so viel Vergangenheit lädt der Bot für seine Berechnungen
        zeitraum_backtest="2y",      # Yahoo liefert Stundenkerzen für bis zu 2 Jahre
        pruef_abstand=900,           # alle 15 Minuten nachschauen
        ema_kurz=20,                 # schneller Durchschnitt (in Kerzen)
        ema_lang=50,                 # langsamer Durchschnitt
        trend_ema=200,               # langer Trend (ca. 1 Monat): nur darüber kaufen
        rsi_min_kauf=50,             # nur kaufen, wenn Schwung nach oben da ist ...
        rsi_max_kauf=70,             # ... aber nicht schon überkauft
        stop_loss=0.04,              # verkaufen bei -4 %
        take_profit=0.10,            # Gewinn mitnehmen bei +10 %
        trailing_stop=0.05,          # verkaufen, wenn Kurs 5 % unter das Hoch seit Kauf fällt
        verkauf_bei_trendwende=False,
        verkauf_unter_trend=True,    # verkaufen, wenn der lange Trend bricht
        nichts_ueber_nacht=False,
        sperre_stunden=24,           # nach Verkauf diese Aktie 24 h nicht wieder kaufen
        max_kaeufe_pro_tag=2,
        # Weitere Möglichkeiten (im Backtest Nov. 2026 jeweils schlechter, daher aus):
        # gewinnschutz_ab=0.03,      # ab +3 % im Plus nicht mehr unter den Kaufpreis fallen lassen
        # tauschen=True,             # Plätze voll: schwächste Position (nur im Plus) gegen neuen Kandidaten tauschen
    ),
    "offensiv": dict(
        titel="Offensiv (Momentum)",
        beschreibung="Stundenkerzen, kauft die Aktien, die in den letzten Tagen am stärksten gestiegen sind, "
                     "setzt größere Beträge, sichert Gewinne schneller.",
        intervall="1h",
        zeitraum_live="60d",
        zeitraum_backtest="2y",
        pruef_abstand=900,
        ema_kurz=20,
        ema_lang=50,
        trend_ema=200,
        rsi_min_kauf=0,
        rsi_max_kauf=75,
        stop_loss=0.03,              # schneller raus bei Verlust
        take_profit=0.08,
        trailing_stop=0.04,
        verkauf_bei_trendwende=True,
        verkauf_unter_trend=True,
        nichts_ueber_nacht=False,
        sperre_stunden=24,
        max_kaeufe_pro_tag=3,
        einstieg="momentum",         # nicht auf ein Kreuz warten, sondern die stärksten Werte kaufen
        momentum_kerzen=45,          # Anstieg der letzten ca. 5 Handelstage
        momentum_min=0.03,           # mindestens +3 % in diesen 5 Tagen
        max_anteil=0.33,             # bis zu 33 % des Depots pro Aktie
        max_positionen=3,
    ),
    "turbo": dict(
        titel="Turbo (1 Rakete)",
        beschreibung="Stundenkerzen, steckt fast alles in den einen Wert, der in den letzten ca. 3 Tagen "
                     "am stärksten gestiegen ist. Sehr riskant: großer Gewinn oder großer Verlust.",
        # 2-Wochen-Test (Nov. 2026, 500 EUR, 1 EUR Gebühr, 96 Fenster in 2 Jahren, ohne Notbremse):
        # 60 % der Fenster im Plus, 27 % über +5 %, 6 % über +10 %, Mittel +0,9 %, bestes +16,6 %, schlechtestes -18,3 %.
        # Mit Notbremse (-5 %) nur 49 % im Plus. Zum Vergleich "Vorsichtig": 15 % im Plus.
        intervall="1h",
        zeitraum_live="60d",
        zeitraum_backtest="2y",
        pruef_abstand=900,
        ema_kurz=10,
        ema_lang=30,
        trend_ema=None,
        rsi_min_kauf=0,
        rsi_max_kauf=80,
        stop_loss=0.05,
        take_profit=0.15,
        trailing_stop=0.06,
        verkauf_bei_trendwende=False,
        verkauf_unter_trend=False,
        nichts_ueber_nacht=False,
        sperre_stunden=24,
        max_kaeufe_pro_tag=2,
        einstieg="momentum",
        momentum_kerzen=24,          # Anstieg der letzten 24 Stundenkerzen (ca. 3 Handelstage)
        momentum_min=0.05,           # mindestens +5 %
        max_anteil=0.70,             # 70 % in einen Wert, der Rest bleibt als Puffer
        # 2-Wochen-Test (20.11.2026, 70 Werte, mit Notbremse): 70 % statt 95 % -> 57 % statt 53 % der Fenster im Plus,
        # nur 28 % statt 36 % unter -5 %, schlechtestes -11 % statt -14,6 %, Mittel +1,2 % statt +1,4 %.
        # 50 %: noch sicherer, aber nur 16 % der Fenster über +5 %. Engerer Stop-Loss (3-4 %) brachte nichts.
        max_positionen=1,
        # Gewinn-Prüfung vor dem Kauf (früheres Verhalten desselben Signals beim selben Wert) ist eingebaut, aber aus:
        # Im 2-Wochen-Test (Nov. 2026) war sie in allen Varianten schlechter (z. B. 34-41 % der Fenster im Plus statt 47 %).
        # pruefung_horizont=24,      # einschalten: nach ca. 3 Tagen nachschauen (Einstellungen siehe strategie.py)
    ),
    "schnell": dict(
        titel="Schnell (Daytrading)",
        beschreibung="5-Minuten-Kerzen, reagiert auf jede kleine Bewegung, verkauft abends alles, sehr viele Trades.",
        intervall="5m",
        zeitraum_live="5d",
        zeitraum_backtest="60d",     # Yahoo liefert 5-Minuten-Kerzen nur für 60 Tage
        pruef_abstand=300,
        ema_kurz=9,
        ema_lang=21,
        trend_ema=None,
        rsi_min_kauf=0,
        rsi_max_kauf=70,
        stop_loss=0.02,
        take_profit=0.04,
        trailing_stop=0.015,
        verkauf_bei_trendwende=True,
        verkauf_unter_trend=False,
        nichts_ueber_nacht=True,
        sperre_stunden=0,
        max_kaeufe_pro_tag=999,
    ),
}

# Motoren mit Nachrichten (öffentliche Schlagzeilen, siehe nachrichten.py). Sie wirken nur live in der Cloud
# und laufen dort als Schatten-Depots im Live-Vergleich mit; im Rückblick-Test handeln sie wie Turbo bzw. ohne News.
MOTOREN["turbo_news"] = dict(
    MOTOREN["turbo"],
    titel="Turbo + News",
    beschreibung="Wie Turbo, kauft aber nur, wenn die Schlagzeilen der letzten 2 Tage eher positiv sind, "
                 "und verkauft sofort bei deutlich schlechten Nachrichten.",
    news_min=1,
    news_verkauf=-3,
)
MOTOREN["news_rakete"] = dict(
    MOTOREN["turbo"],
    titel="News-Rakete",
    beschreibung="Steigt früher ein als Turbo (schon ab +3 % in ca. 3 Tagen), aber nur bei klar positiven "
                 "Schlagzeilen. Verkauft bei deutlich schlechten Nachrichten.",
    momentum_min=0.03,
    news_min=2,
    news_verkauf=-3,
)
MOTOREN["radar"] = dict(
    MOTOREN["turbo"],
    titel="Radar (alles)",
    beschreibung="Sucht in allem, was der Bot kennt, plus 41 weiteren Werten (große US-Aktien, Branchen-ETFs, Gold, "
                 "Silber, Platin, gehebelte ETFs) den Wert, der in ca. 3 Tagen mind. 4 % gestiegen ist UND gute "
                 "Nachrichten hat. Verkauft bei deutlich schlechten Nachrichten. Sehr riskant.",
    momentum_min=0.04,
    news_min=1,
    news_verkauf=-3,
    alle_werte=True,
)
RSI_PERIODE = 14

# --- Handelszeiten Xetra (deutsche Zeit) ---
ZEITZONE = "Europe/Berlin"
BOERSE_AUF = "09:00"
BOERSE_ZU = "17:30"
ALLES_VERKAUFEN_AB = "17:20"  # nur Daytrading-Motor: nichts über Nacht halten
KEINE_KAEUFE_VOR = "09:30"    # erste halbe Stunde ist oft sehr wild
KEINE_KAEUFE_VOR_ZAHLEN_TAGE = 2  # keine Aktie kaufen, deren Quartalszahlen in 0-2 Tagen kommen (braucht FINNHUB_KEY)
KEINE_KAEUFE_AB = None        # z. B. "16:00": danach keine neuen Aktien/ETFs mehr (Kurssprung über Nacht), Krypto weiter.
                              # Getestet mit Turbo (Nov. 2026): 15-17 Uhr waren alle schlechter als ohne, daher aus.

# --- Dateien ---
DEPOT_DATEI = "depot.json"
TRADES_DATEI = "trades.csv"
VERLAUF_DATEI = "verlauf.csv"
# Automatische Motorwahl: Jeden Montag schaut der Bot in den Live-Vergleich (Schatten-Depots). Hat ein anderer Motor
# in den letzten AUTO_MOTOR_TAGE Tagen mindestens AUTO_MOTOR_VORSPRUNG mehr verdient als der aktuelle (und liegt im Plus),
# wechselt der echte Bot auf ihn und meldet sich in Telegram. False = aus, du wählst den Motor selbst.
AUTO_MOTORWAHL = False
# Aus nach dem Rückblick-Test (03.12.2026, 04.03.2024-30.11.2026, Stundenkerzen, ohne Notbremse, 5 € je Wechsel):
# Turbo fest -2 %, Vorsichtig fest -83 %, Offensiv fest -59 %, MSCI World halten +44 %. Die Montags-Wahl zwischen den
# Motoren lag in allen 9 Einstellungen (7/14/28 Tage, 0/2/5 % Vorsprung) unter Turbo fest (bestenfalls -6 %),
# weil sie nach Glückssträhnen auf schwächere Motoren wechselt. Wieder einschalten, wenn der Live-Vergleich
# über Wochen klar etwas anderes zeigt (z. B. ein News-Motor dauerhaft vorne).
AUTO_MOTOR_TAGE = 14
AUTO_MOTOR_VORSPRUNG = 0.02     # 2 Prozentpunkte Vorsprung, damit er nicht wegen Zufall hin und her wechselt
MOTOR_DATEI = "motor.txt"  # merkt sich den auf der Webseite gewählten Motor

# --- Webseite ---
WEB_PORT = 8050
WEBSEITE_URL = "https://arbes03.github.io/trading-bot/"
# Stimme für „Wie läuft's?“ (Microsoft-Neural-Stimme, kostenlos). Andere gute Stimmen:
# "de-DE-SeraphinaMultilingualNeural" (Frau), "de-DE-ConradNeural" (Mann), "de-DE-KatjaNeural" (Frau)
LAGE_STIMME = "de-DE-FlorianMultilingualNeural"
LAGE_TEMPO = "+5%"                 # etwas schneller als normal klingt natürlicher

# --- Handy-Nachrichten (App "ntfy") ---
NTFY_SERVER = "https://ntfy.sh"
NACHRICHT_BEI_TRADES = True        # bei jedem Kauf und Verkauf
NACHRICHT_TAGESABSCHLUSS = True    # einmal pro Handelstag nach Börsenschluss
MORGENGRUSS_AB = "08:00"           # jeden Morgen (auch am Wochenende): "Ich laufe" + Ziele + Wochenplan, None = aus
ZWISCHENSTAND_UM = ["12:00"]       # zusätzliche Stand-Nachrichten an Handelstagen (deutsche Zeit), [] = keine
BENACHRICHTIGUNG_DATEI = "benachrichtigung.json"  # merkt sich, wann der letzte Tagesabschluss kam
