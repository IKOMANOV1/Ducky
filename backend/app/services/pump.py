"""Wykrywacz pompowania (pump and dump).

Sygnał pojawia się, gdy jednocześnie:
- cena wzrosła w ciągu 1 h o co najmniej `change_pct` (albo w ciągu 3 h o 1,6 × `change_pct`),
- wolumen świecy jest co najmniej `volume_x` razy większy od mediany z poprzednich 24 h.
Brak wiadomości wyjaśniających ruch podnosi poziom ostrzeżenia: gwałtowny wzrost bez
informacji fundamentalnych jest typowy dla skoordynowanego pompowania.
"""

from statistics import median


def detect_pump(closes: list[float], volumes: list[float], news_6h: int,
                change_pct: float, volume_x: float) -> dict | None:
    if len(closes) < 28:
        return None
    best = None
    # Sprawdzamy bieżącą (niepełną) i ostatnią zamkniętą świecę.
    for end in (len(closes) - 1, len(closes) - 2):
        c1 = (closes[end] / closes[end - 1] - 1) * 100
        c3 = (closes[end] / closes[end - 3] - 1) * 100
        base = median(volumes[end - 24:end]) or 1e-12
        ratio = volumes[end] / base
        if (c1 >= change_pct or c3 >= 1.6 * change_pct) and ratio >= volume_x:
            if best is None or c3 > best["change_3h_pct"]:
                best = {"change_1h_pct": round(c1, 2), "change_3h_pct": round(c3, 2), "volume_ratio": round(ratio, 1)}
    if best is None:
        return None
    if news_6h == 0:
        best.update(level="alert", message=(
            f"Gwałtowny wzrost o {best['change_3h_pct']:.1f}% przy {best['volume_ratio']:.0f}× większym wolumenie "
            "i bez wiadomości, które by go wyjaśniały. Możliwe pompowanie — zachowaj ostrożność."))
    else:
        best.update(level="warning", message=(
            f"Gwałtowny wzrost o {best['change_3h_pct']:.1f}% przy {best['volume_ratio']:.0f}× większym wolumenie. "
            f"W ostatnich 6 h pojawiło się wiadomości: {news_6h} — sprawdź, czy wyjaśniają ruch."))
    best["news_6h"] = news_6h
    return best
