"""Deutsche Ortszeit für die Ticker-Zeiten, ohne Zusatzpaket (Windows-Python bringt keine Zeitzonendaten mit).

Sommerzeit (MESZ, +02:00) gilt vom letzten Sonntag im März, 2 Uhr, bis zum letzten Sonntag im Oktober, 3 Uhr.
Sonst gilt MEZ (+01:00).
"""
import html
import re
from datetime import date, datetime, timedelta, timezone

MESZ = timezone(timedelta(hours=2))
MEZ = timezone(timedelta(hours=1))
MONATE = {m: i for i, m in enumerate(
    "Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split(), 1)}
WOCHENTAGE = "Montag Dienstag Mittwoch Donnerstag Freitag Samstag Sonntag".split()


def _letzter_sonntag(jahr, monat, stunde):
    d = datetime(jahr, monat, 31, stunde)  # März und Oktober haben 31 Tage
    return d - timedelta(days=(d.weekday() + 1) % 7)


def ortszeit(jahr, monat, tag, stunde, minute):
    d = datetime(jahr, monat, tag, stunde, minute)
    sommer = _letzter_sonntag(jahr, 3, 2) <= d < _letzter_sonntag(jahr, 10, 3)
    return d.replace(tzinfo=MESZ if sommer else MEZ)


def tage(live):
    """Alle Tagestrenner des Tickers als (Tag, Monat, Jahr), in der Reihenfolge der Seite (neueste zuerst).

    Im Trenner steht kein Jahr. Die älteste Meldung trägt es in ihrer ID (m-JJMMTT-...), von dort wird nach oben
    gezählt: Springt das Datum zurück, etwa von Dezember auf Januar, beginnt ein neues Jahr. Der Wochentag dient als Probe.
    """
    kopf = []
    for t in re.findall(r'<li[^>]*class="day"[^>]*>(.*?)</li>', live, flags=re.S):
        m = re.search(r"(\w+),\s*(\d{1,2})\.\s*(\w+)", html.unescape(re.sub(r"<[^>]+>", " ", t)))
        kopf.append((m.group(1), int(m.group(2)), MONATE[m.group(3)]))
    jahr = 2000 + int(re.findall(r'<li[^>]*id="m-(\d{2})\d{4}-', live)[-1])
    out, vorher = [], (0, 0)
    for wt, tag, monat in reversed(kopf):
        if (monat, tag) < vorher:
            jahr += 1
        vorher = (monat, tag)
        if WOCHENTAGE[date(jahr, monat, tag).weekday()] != wt:
            raise SystemExit(f"Tagestrenner prüfen: {wt}, {tag}. {monat}. passt nicht zu {jahr} (Wochentag oder Reihenfolge falsch)")
        out.append((tag, monat, jahr))
    return out[::-1]
