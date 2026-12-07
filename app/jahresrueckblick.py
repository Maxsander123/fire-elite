"""Jahresrückblick (Issue #43): Zahlen eines Jahres als Seite und als PDF.

Das PDF erzeugt WeasyPrint aus HTML (ohne JavaScript), deshalb sind Balken
einfache Divs und die Karte ein statisches Bild aus OpenStreetMap-Kacheln mit
den Einsatzorten darüber. Sind die Kacheln nicht erreichbar, zeigt das PDF die
Punkte ohne Hintergrund.

Am 1. Januar verschickt der Scheduler den Rückblick fürs Vorjahr als PDF über
die Kanäle aus dem Profil (Telegram, Signal, E-Mail).
"""
import base64
import logging
import math
import os
import threading
import time
import urllib.request
from collections import Counter
from datetime import datetime

import crud
import models
import personalakte
from crud import BERLIN, MONTH_SHORT, WEEKDAYS, format_duration

logger = logging.getLogger("jahresrueckblick")

KARTE_FARBEN = {
    models.Art.brand.value: "#e03131",
    models.Art.th.value: "#1c7ed6",
    models.Art.dienstleistung.value: "#2f9e44",
    models.Art.gefahrstoffe.value: "#f08c00",
}


def _range(jahr):
    start = datetime(jahr, 1, 1, tzinfo=BERLIN)
    end = datetime(jahr + 1, 1, 1, tzinfo=BERLIN)
    return start, end


def _bars(counter, labels):
    """[{label, count, pct}] mit pct relativ zum größten Wert (für CSS-Balken)."""
    top = max(counter.values(), default=0)
    return [{"label": lab, "count": counter[i], "pct": round(counter[i] / top * 100) if top else 0}
            for i, lab in labels]


def data(db, jahr: int) -> dict:
    start, end = _range(jahr)
    einsaetze = (db.query(models.Einsatz)
                 .filter(models.Einsatz.start >= start, models.Einsatz.start < end)
                 .order_by(models.Einsatz.start).all())
    uebungen = (db.query(models.Uebung)
                .filter(models.Uebung.start >= start, models.Uebung.start < end)
                .order_by(models.Uebung.start).all())
    vorjahr = (db.query(models.Einsatz)
               .filter(models.Einsatz.start >= _range(jahr - 1)[0], models.Einsatz.start < start).count())

    def secs(rows):
        return sum((r.ende - r.start).total_seconds() for r in rows)

    local = [r.start.astimezone(BERLIN) for r in einsaetze]
    arten = Counter(r.art.value for r in einsaetze)
    art_bars = _bars(arten, [(a, a) for a, _ in arten.most_common()])
    for b in art_bars:
        b["color"] = KARTE_FARBEN.get(b["label"], "#888")
    monate = _bars(Counter(l.month for l in local), [(m + 1, MONTH_SHORT[m]) for m in range(12)])
    stunden = Counter(l.hour // 3 for l in local)
    tageszeit = _bars(stunden, [(i, f"{i * 3:02d}–{i * 3 + 3:02d}") for i in range(8)])
    wochentage = _bars(Counter(l.weekday() for l in local), [(i, WEEKDAYS[i][1][:2]) for i in range(7)])

    laengster = max(einsaetze, key=lambda r: r.ende - r.start, default=None)
    tage = Counter(l.date() for l in local)
    staerkster_tag = max(tage.items(), key=lambda kv: (kv[1], -kv[0].toordinal()), default=None)
    nacht = sum(1 for l in local if l.hour >= 22 or l.hour < 6)
    agt_einsaetze = [r for r in einsaetze if r.angeschnauft]
    agt_uebungen = [r for r in uebungen if r.angeschnauft]

    akte = db.query(models.Personalakte).first()
    akte_rows = [e for e in personalakte.eintraege(db) if e.datum and e.datum.year == jahr]
    atemschutz = (db.query(models.AtemschutzEintrag)
                  .filter(models.AtemschutzEintrag.datum >= start.date(),
                          models.AtemschutzEintrag.datum < end.date()).all())

    points = [{"lat": r.lat, "lon": r.lon, "color": KARTE_FARBEN.get(r.art.value, "#888"),
               "nummer": r.nummer, "id": r.id, "art": r.art.value,
               "datum": r.start.astimezone(BERLIN).strftime("%d.%m.%Y"), "stichwort": r.alarmierung or ""}
              for r in einsaetze if r.lat is not None and r.lon is not None]

    return {
        "jahr": jahr,
        "name": akte.name if akte else None,
        "feuerwehr": akte.feuerwehr if akte else None,
        "einsaetze": len(einsaetze),
        "vorjahr": vorjahr,
        "einsatz_stunden": round(secs(einsaetze) / 3600, 1),
        "uebungen": len(uebungen),
        "uebung_stunden": round(secs(uebungen) / 3600, 1),
        "gesamt_stunden": round((secs(einsaetze) + secs(uebungen)) / 3600, 1),
        "arten": art_bars,
        "monate": monate,
        "tageszeit": tageszeit,
        "wochentage": wochentage,
        "nacht": nacht,
        "wochenende": sum(1 for l in local if l.weekday() >= 5),
        "laengster": {
            "nummer": laengster.nummer, "id": laengster.id,
            "dauer": format_duration((laengster.ende - laengster.start).total_seconds()),
            "datum": laengster.start.astimezone(BERLIN).strftime("%d.%m.%Y"),
            "stichwort": laengster.alarmierung,
        } if laengster else None,
        "staerkster_tag": {"datum": staerkster_tag[0].strftime("%d.%m.%Y"), "count": staerkster_tag[1]}
        if staerkster_tag and staerkster_tag[1] > 1 else None,
        "agt_einsaetze": len(agt_einsaetze),
        "agt_minuten": sum(r.agt_dauer_min or 0 for r in agt_einsaetze) + sum(r.agt_dauer_min or 0 for r in agt_uebungen),
        "agt_uebungen": len(agt_uebungen),
        "atemschutz_nachweise": len(atemschutz),
        "akte": [{"bereich": models.AKTE_BEREICHE.get(e.bereich, e.bereich), "titel": e.titel,
                  "datum": e.datum.strftime("%d.%m.%Y")} for e in sorted(akte_rows, key=lambda e: e.datum)],
        "points": points,
        "ohne_position": len(einsaetze) - len(points),
    }


def jahre(db):
    """Jahre mit Einsätzen oder Übungen, neueste zuerst (für die Auswahl)."""
    found = {r.start.astimezone(BERLIN).year for r in db.query(models.Einsatz.start).all()}
    found |= {r.start.astimezone(BERLIN).year for r in db.query(models.Uebung.start).all()}
    found.add(datetime.now(BERLIN).year)
    return sorted(found, reverse=True)


# ------------------------------------------------------------ statische Karte

MAP_W, MAP_H = 680, 340
TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
_tile_cache = {}
_tile_lock = threading.Lock()


def _px(lat, lon, z):
    n = 256 * 2 ** z
    x = (lon + 180) / 360 * n
    lat_r = math.radians(max(min(lat, 85.0511), -85.0511))
    y = (1 - math.log(math.tan(lat_r) + 1 / math.cos(lat_r)) / math.pi) / 2 * n
    return x, y


def _zoom(points, w, h, pad=40):
    if len(points) == 1:
        return 14
    for z in range(16, 1, -1):
        xs, ys = zip(*(_px(p["lat"], p["lon"], z) for p in points))
        if max(xs) - min(xs) <= w - 2 * pad and max(ys) - min(ys) <= h - 2 * pad:
            return z
    return 2


def _fetch_tile(z, x, y, app_version):
    key = (z, x, y)
    with _tile_lock:
        if key in _tile_cache:
            return _tile_cache[key]
    repo = os.environ.get("GITHUB_REPO", "siliconserver/fire-elite")
    req = urllib.request.Request(TILE_URL.format(z=z, x=x, y=y), headers={
        "User-Agent": f"fire-elite/{app_version} (+https://github.com/{repo})",
    })
    with urllib.request.urlopen(req, timeout=10) as resp:
        data = resp.read()
    with _tile_lock:
        if len(_tile_cache) > 500:
            _tile_cache.clear()
        _tile_cache[key] = data
    time.sleep(0.05)
    return data


def static_map(points, app_version, fetch=None) -> dict:
    """Bausteine für eine Karte ohne JavaScript: Kacheln als data-URIs mit
    Position und die Punkte in Pixeln. tiles ist leer, wenn OSM nicht
    erreichbar war."""
    if not points:
        return None
    fetch = fetch or _fetch_tile
    z = _zoom(points, MAP_W, MAP_H)
    xs, ys = zip(*(_px(p["lat"], p["lon"], z) for p in points))
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    x0, y0 = cx - MAP_W / 2, cy - MAP_H / 2
    tiles = []
    try:
        for tx in range(int(x0 // 256), int((x0 + MAP_W) // 256) + 1):
            for ty in range(int(y0 // 256), int((y0 + MAP_H) // 256) + 1):
                if not 0 <= ty < 2 ** z:
                    continue
                png = fetch(z, tx % (2 ** z), ty, app_version)
                tiles.append({
                    "src": "data:image/png;base64," + base64.b64encode(png).decode(),
                    "left": round(tx * 256 - x0), "top": round(ty * 256 - y0),
                })
    except Exception as exc:
        logger.warning("OSM-Kacheln nicht erreichbar, Karte ohne Hintergrund: %s", exc)
        tiles = []
    dots = [{"x": round(x - x0, 1), "y": round(y - y0, 1), "color": p["color"]}
            for p, x, y in zip(points, xs, ys)]
    return {"w": MAP_W, "h": MAP_H, "tiles": tiles, "dots": dots}


# ---------------------------------------------------------------------- PDF

_env = None


def _templates():
    global _env
    if _env is None:
        from jinja2 import Environment, FileSystemLoader, select_autoescape
        _env = Environment(
            loader=FileSystemLoader(os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")),
            autoescape=select_autoescape(["html"]),
        )
    return _env


def render_pdf(db, jahr: int, app_version: str) -> bytes:
    from weasyprint import HTML  # erst hier: braucht Pango im System

    d = data(db, jahr)
    html = _templates().get_template("jahresrueckblick_pdf.html").render(
        r=d, karte=static_map(d["points"], app_version), app_version=app_version,
        erstellt=datetime.now(BERLIN).strftime("%d.%m.%Y"),
    )
    return HTML(string=html).write_pdf()


def text_summary(d) -> str:
    lines = [f"🚒 Dein Jahresrückblick {d['jahr']}"]
    diff = d["einsaetze"] - d["vorjahr"]
    trend = f" ({'+' if diff >= 0 else ''}{diff} zum Vorjahr)" if d["vorjahr"] else ""
    lines.append(f"{d['einsaetze']} Einsätze{trend}, {str(d['einsatz_stunden']).replace('.', ',')} Stunden")
    if d["uebungen"]:
        lines.append(f"{d['uebungen']} Übungen, {str(d['uebung_stunden']).replace('.', ',')} Stunden")
    if d["agt_minuten"]:
        lines.append(f"{d['agt_minuten']} Minuten unter Atemschutz")
    if d["laengster"]:
        lines.append(f"Längster Einsatz: #{d['laengster']['nummer']} am {d['laengster']['datum']} ({d['laengster']['dauer']})")
    lines.append("Alle Details stehen im angehängten PDF.")
    return "\n".join(lines)


# ---------------------------------------------------------------- Versand

def send(db, jahr: int, app_version: str, only_user=None) -> list:
    """Schickt den Rückblick eines Jahres als PDF an alle Benutzer des
    Mandanten mit eingeschalteten Kanälen (oder nur an only_user) und per
    Mail an den Report-Empfänger. Gibt [(Kanal, Fehler oder None)] zurück."""
    import emailer
    import notifier

    d = data(db, jahr)
    pdf = render_pdf(db, jahr, app_version)
    filename = f"jahresrueckblick-{jahr}.pdf"
    notification = notifier.Notification(
        kind="jahresrueckblick", text=text_summary(d), subject=f"Fire Elite: Jahresrückblick {jahr}",
        attachment=(filename, pdf, "application/pdf"),
    )
    users = [only_user] if only_user else db.query(models.User).filter(models.User.notify_channels != "").all()
    results = []
    for user in users:
        results += notifier.send_to_user(user, notification)
    if not only_user:
        settings = crud.get_settings(db)
        if settings.admin_email:
            emailer.send_mail(settings.admin_email, notification.subject, notification.text,
                              attachments=[notification.attachment])
    return results


def run_yearly(app_version: str, now=None):
    """Täglich um 9 Uhr: in der ersten Januarwoche den Rückblick fürs Vorjahr
    verschicken, je Mandant genau einmal (nachgeholt, falls der Server am
    1. Januar aus war)."""
    import tenancy

    now = now or datetime.now(BERLIN)
    if now.month != 1 or now.day > 7:
        return
    jahr = now.year - 1
    sysdb = tenancy.system_session()
    try:
        tenant_ids = [t.id for t in sysdb.query(models.Tenant).all()]
    finally:
        sysdb.close()
    for tenant_id in tenant_ids:
        db = tenancy.tenant_session(tenant_id)
        try:
            settings = crud.get_settings(db)
            if settings.rueckblick_gesendet == jahr:
                continue
            send(db, jahr, app_version)
            settings.rueckblick_gesendet = jahr
            db.commit()
            logger.info("Jahresrückblick %s für Mandant %s verschickt", jahr, tenant_id)
        except Exception:
            logger.exception("Jahresrückblick für Mandant %s fehlgeschlagen", tenant_id)
        finally:
            db.close()
