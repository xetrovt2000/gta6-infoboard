"""Deutsche Ortszeit für die Ticker-Zeiten, ohne Zusatzpaket (Windows-Python bringt keine Zeitzonendaten mit).

Sommerzeit (MESZ, +02:00) gilt vom letzten Sonntag im März, 2 Uhr, bis zum letzten Sonntag im Oktober, 3 Uhr.
Sonst gilt MEZ (+01:00).
"""
from datetime import datetime, timedelta, timezone

MESZ = timezone(timedelta(hours=2))
MEZ = timezone(timedelta(hours=1))


def _letzter_sonntag(jahr, monat, stunde):
    d = datetime(jahr, monat, 31, stunde)  # März und Oktober haben 31 Tage
    return d - timedelta(days=(d.weekday() + 1) % 7)


def ortszeit(jahr, monat, tag, stunde, minute):
    d = datetime(jahr, monat, tag, stunde, minute)
    sommer = _letzter_sonntag(jahr, 3, 2) <= d < _letzter_sonntag(jahr, 10, 3)
    return d.replace(tzinfo=MESZ if sommer else MEZ)
