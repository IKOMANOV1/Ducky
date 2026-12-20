"""Analiza sentymentu nagłówków wiadomości.

Bazą jest słownikowy model VADER (Hutto, Gilbert 2014). Ogólny słownik VADER
słabo rozpoznaje język rynków finansowych (np. „surges”, „rally”, „hack”),
dlatego uzupełniamy go słownikiem domenowym. Wartość `compound` mieści się
w przedziale [-1, 1].
"""

from functools import lru_cache

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

# Słownik domenowy: słowo -> waga (skala VADER: od -4 do 4).
CRYPTO_LEXICON: dict[str, float] = {
    # pozytywne
    "surge": 2.0, "surges": 2.0, "surged": 2.0, "soar": 2.2, "soars": 2.2, "soared": 2.2,
    "rally": 1.8, "rallies": 1.8, "rallied": 1.8, "jump": 1.3, "jumps": 1.3, "jumped": 1.3,
    "gain": 1.2, "gains": 1.2, "climb": 1.2, "climbs": 1.2, "rebound": 1.4, "rebounds": 1.4,
    "bullish": 2.2, "breakout": 1.6, "inflows": 1.5, "inflow": 1.5, "adoption": 1.4,
    "approval": 1.8, "approves": 1.8, "approved": 1.8, "upgrade": 1.2, "partnership": 1.3,
    "record": 1.0, "ath": 2.0, "high": 0.6, "highs": 0.8, "recovers": 1.3, "recovery": 1.3,
    # negatywne
    "crash": -2.8, "crashes": -2.8, "crashed": -2.8, "plunge": -2.5, "plunges": -2.5, "plunged": -2.5,
    "slump": -2.0, "slumps": -2.0, "tumble": -2.0, "tumbles": -2.0, "drop": -1.3, "drops": -1.3,
    "fall": -1.2, "falls": -1.2, "fell": -1.2, "dip": -0.8, "dips": -0.8, "sell-off": -2.0, "selloff": -2.0,
    "bearish": -2.2, "outflows": -1.5, "outflow": -1.5, "liquidation": -1.8, "liquidations": -1.8,
    "hack": -2.8, "hacked": -2.8, "exploit": -2.5, "exploited": -2.5, "scam": -3.0, "fraud": -3.0,
    "rug": -2.5, "lawsuit": -2.0, "sues": -2.0, "sued": -2.0, "charges": -1.5, "ban": -2.0, "bans": -2.0,
    "banned": -2.0, "delist": -2.0, "delisting": -2.0, "bankruptcy": -3.0, "insolvent": -3.0,
    "lows": -0.8, "low": -0.5, "fud": -1.5, "dump": -2.2, "dumps": -2.2,
}

POSITIVE_THRESHOLD = 0.15
NEGATIVE_THRESHOLD = -0.15


@lru_cache(maxsize=1)
def _analyzer() -> SentimentIntensityAnalyzer:
    analyzer = SentimentIntensityAnalyzer()
    analyzer.lexicon.update(CRYPTO_LEXICON)
    return analyzer


def score(text: str) -> float:
    """Zwraca wynik compound z przedziału [-1, 1]."""
    return round(_analyzer().polarity_scores(text)["compound"], 3)


def label(value: float | None) -> str:
    if value is None:
        return "neutral"
    if value >= POSITIVE_THRESHOLD:
        return "positive"
    if value <= NEGATIVE_THRESHOLD:
        return "negative"
    return "neutral"
