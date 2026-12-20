"""Parametry detektorów przechowywane w bazie (tabela settings)."""

from sqlalchemy.orm import Session

from app.models import Setting

# klucz -> (wartość domyślna, opis dla panelu administratora)
DEFAULTS: dict[str, tuple[float, str]] = {
    "move_threshold_pct": (2.5, "Minimalna zmiana ceny w ciągu 1 h uznawana za istotny ruch (%)"),
    "move_sigma_k": (3.0, "Ruch musi też przekraczać k odchyleń standardowych zmian godzinowych"),
    "news_before_h": (6.0, "Ile godzin przed ruchem szukać wiadomości"),
    "news_after_h": (2.0, "Ile godzin po ruchu szukać wiadomości"),
    "pump_change_pct": (5.0, "Wykrywacz pompowania: wzrost ceny w 1 h (%)"),
    "pump_volume_x": (3.0, "Wykrywacz pompowania: wolumen względem mediany z 24 h (krotność)"),
    "cluster_similarity": (0.35, "Próg podobieństwa nagłówków przy grupowaniu wiadomości (0–1)"),
}


def get_setting(db: Session, key: str) -> float:
    row = db.get(Setting, key)
    return row.value if row else DEFAULTS[key][0]


def all_settings(db: Session) -> list[dict]:
    return [
        {"key": k, "value": get_setting(db, k), "default": d, "description": desc}
        for k, (d, desc) in DEFAULTS.items()
    ]


def set_setting(db: Session, key: str, value: float) -> None:
    if key not in DEFAULTS:
        raise KeyError(key)
    row = db.get(Setting, key) or Setting(key=key, value=value)
    row.value = value
    db.add(row)
