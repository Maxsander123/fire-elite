"""Personalakte (Issue #41): Stammdaten, Lehrgänge, Führerscheine, Laufbahn.

Eine Akte je Mandant, wie der Atemschutzpass. Atemschutz-Nachweise (G26, UVV,
Belastungsübung, …) werden hier eingetragen, liegen aber weiter in der
Tabelle atemschutz_eintraege; der Pass zeigt sie nur noch an. Die Lehrgänge
AGT und CSA erkennt der Pass am Namen des Lehrgangs.

Foto und Nachweise liegen im Bildordner des Mandanten unter personalakte/,
damit sie in der Sicherung und im tar.gz-Export der Bilder landen.
"""
import json
import re
import shutil
import uuid
from datetime import date
from pathlib import Path

from sqlalchemy import text

import models
import pictures
from atemschutz import WARN_MONTHS, add_months, fmt, today  # noqa: F401  (fmt für Templates)

BUNDESLAENDER = {"RP": "Rheinland-Pfalz", "BW": "Baden-Württemberg"}

# Dienstgrade der Freiwilligen Feuerwehr, aufsteigend.
# RP: Feuerwehrverordnung Rheinland-Pfalz, Anlage 3.
# BW: VwV Feuerwehrbekleidung und Dienstgrade (2022).
_GRUNDSTUFEN = [
    ("Feuerwehrmann", "Feuerwehrfrau"),
    ("Oberfeuerwehrmann", "Oberfeuerwehrfrau"),
    ("Hauptfeuerwehrmann", "Hauptfeuerwehrfrau"),
    ("Löschmeister", "Löschmeisterin"),
    ("Oberlöschmeister", "Oberlöschmeisterin"),
    ("Hauptlöschmeister", "Hauptlöschmeisterin"),
    ("Brandmeister", "Brandmeisterin"),
    ("Oberbrandmeister", "Oberbrandmeisterin"),
    ("Hauptbrandmeister", "Hauptbrandmeisterin"),
]


def _beide(paare):
    return [name for paar in paare for name in paar]


DIENSTGRADE = {
    "RP": _beide([("Feuerwehrmannanwärter", "Feuerwehrfrauanwärterin")] + _GRUNDSTUFEN + [
        ("Stellvertretender Wehrleiter", "Stellvertretende Wehrleiterin"),
        ("Wehrleiter", "Wehrleiterin"),
    ]),
    "BW": _beide(_GRUNDSTUFEN),
}

_FUNKTIONEN_ALLGEMEIN = [
    "Truppführer", "Gruppenführer", "Zugführer", "Gerätewart", "Atemschutzgerätewart",
    "Jugendfeuerwehrwart", "Ausbilder", "Sicherheitsbeauftragter", "Kassenverwalter", "Schriftführer",
]
FUNKTIONEN = {
    "RP": ["Wehrführer", "Stellvertretender Wehrführer", "Wehrleiter", "Stellvertretender Wehrleiter"]
          + _FUNKTIONEN_ALLGEMEIN,
    "BW": ["Kommandant", "Stellvertretender Kommandant", "Abteilungskommandant",
           "Stellvertretender Abteilungskommandant"] + _FUNKTIONEN_ALLGEMEIN,
}

AGT_LEHRGANG = "Atemschutzgeräteträger (AGT)"
CSA_LEHRGANG = "Chemikalienschutzanzug (CSA)"
LEHRGAENGE = [
    "Truppmann Teil 1 (Grundausbildung)", "Truppmann Teil 2", "Sprechfunker / Digitalfunk",
    AGT_LEHRGANG, CSA_LEHRGANG, "Maschinist", "Truppführer", "Technische Hilfeleistung",
    "ABC-Einsatz", "Motorsägenführer", "Gruppenführer", "Zugführer", "Verbandsführer",
    "Atemschutzgerätewart", "Gerätewart", "Ausbilder", "Erste Hilfe", "Sanitätsausbildung",
]

FUEHRERSCHEINE = [
    "B", "BE", "C1", "C1E", "C", "CE", "D1", "D1E", "D", "DE", "T", "L",
    "Feuerwehrführerschein bis 4,75 t", "Feuerwehrführerschein bis 7,5 t",
]
# Klassen, die nach 5 Jahren verlängert werden müssen
BEFRISTET = re.compile(r"^(C|C1|CE|C1E|D|D1|DE|D1E)$")

AUSZEICHNUNGEN = [
    "Leistungsabzeichen Bronze", "Leistungsabzeichen Silber", "Leistungsabzeichen Gold",
    "Feuerwehr-Ehrenzeichen", "Feuerwehr-Ehrenzeichen Silber", "Feuerwehr-Ehrenzeichen Gold",
    "Ehrennadel", "Ehrenmitglied",
]

JUBILAEEN = (10, 25, 40, 50, 60)

NACHWEIS_EXTENSIONS = pictures.ALLOWED_EXTENSIONS | {".pdf"}


def dienstgrade(bundesland):
    if bundesland in DIENSTGRADE:
        return DIENSTGRADE[bundesland]
    seen = []
    for liste in DIENSTGRADE.values():
        seen += [d for d in liste if d not in seen]
    return seen


def funktionen(bundesland):
    if bundesland in FUNKTIONEN:
        return FUNKTIONEN[bundesland]
    seen = []
    for liste in FUNKTIONEN.values():
        seen += [f for f in liste if f not in seen]
    return seen


# ----------------------------------------------------------------- Daten

def get_akte(db) -> "models.Personalakte":
    a = db.query(models.Personalakte).first()
    if not a:
        a = models.Personalakte()
        db.add(a)
        db.commit()
        db.refresh(a)
    return a


def eintraege(db, bereich=None):
    q = db.query(models.AkteEintrag)
    if bereich:
        q = q.filter(models.AkteEintrag.bereich == bereich)
    return q.order_by(models.AkteEintrag.datum.desc().nullslast(), models.AkteEintrag.id.desc()).all()


def ist_agt(titel: str) -> bool:
    t = (titel or "").lower()
    return "atemschutzgeräteträger" in t or bool(re.search(r"\bagt\b", t))


def ist_csa(titel: str) -> bool:
    t = (titel or "").lower()
    return "chemikalienschutz" in t or bool(re.search(r"\bcsa\b", t))


def atemschutz_lehrgaenge(db):
    """(AGT-Datum, CSA-Datum) aus den Lehrgängen, jeweils der früheste."""
    agt = csa = None
    for e in eintraege(db, "lehrgang"):
        if not e.datum:
            continue
        if ist_agt(e.titel) and (agt is None or e.datum < agt):
            agt = e.datum
        if ist_csa(e.titel) and (csa is None or e.datum < csa):
            csa = e.datum
    return agt, csa


def laufbahn(rows, now=None):
    """Aktueller Dienstgrad und laufende Funktionen."""
    now = now or today()
    befoerderungen = sorted((r for r in rows if r.bereich == "befoerderung" and r.datum),
                            key=lambda r: r.datum)
    dienstgrad = befoerderungen[-1] if befoerderungen else None
    funktionen_jetzt = [r for r in rows if r.bereich == "bestellung"
                        and (not r.datum or r.datum <= now) and (not r.bis or r.bis >= now)]
    return {"dienstgrad": dienstgrad, "funktionen": funktionen_jetzt}


def dienstzeit(eintritt, now=None):
    """Dienstjahre und nächstes Jubiläum ab Eintritt."""
    if not eintritt:
        return None
    now = now or today()
    jahre = now.year - eintritt.year - ((now.month, now.day) < (eintritt.month, eintritt.day))
    naechstes = next((j for j in JUBILAEEN if j > jahre), None)
    erreicht = [j for j in JUBILAEEN if j <= jahre]
    result = {"jahre": max(jahre, 0), "erreicht": erreicht[-1] if erreicht else None, "naechstes": None}
    if naechstes:
        try:
            am = eintritt.replace(year=eintritt.year + naechstes)
        except ValueError:  # 29.02.
            am = date(eintritt.year + naechstes, 3, 1)
        result["naechstes"] = {"jahre": naechstes, "am": am}
    return result


# ------------------------------------------------------------ Führerscheine

def ist_befristet(klasse: str) -> bool:
    return bool(BEFRISTET.match((klasse or "").strip().upper()))


def fuehrerschein_status(e, now=None):
    """ok / warn / bad für einen Führerschein mit Ablaufdatum, sonst None."""
    if not e.bis:
        return None
    now = now or today()
    if e.bis < now:
        return "bad"
    if e.bis <= add_months(now, WARN_MONTHS):
        return "warn"
    return "ok"


def due_reminders(db, now=None):
    """Führerscheine, die in 3 Monaten ablaufen (gelb) oder abgelaufen sind
    (rot); je Stufe eine Erinnerung, gemerkt in der Akte."""
    a = db.query(models.Personalakte).first()
    if not a:
        return []
    try:
        sent = json.loads(a.erinnerungen or "{}")
    except ValueError:
        sent = {}
    due = []
    for e in eintraege(db, "fuehrerschein"):
        state = fuehrerschein_status(e, now)
        key = f"fs-{e.id}"
        if state in (None, "ok"):
            sent.pop(key, None)
            continue
        marker = f"{state}:{e.bis}"
        if sent.get(key) != marker:
            due.append({"state": state, "titel": e.titel, "bis": e.bis})
            sent[key] = marker
    a.erinnerungen = json.dumps(sent)
    db.commit()
    return due


def reminder_text(d) -> str:
    if d["state"] == "bad":
        return f"⚠️ Führerschein {d['titel']}: abgelaufen am {fmt(d['bis'])}."
    return f"Führerschein {d['titel']}: läuft am {fmt(d['bis'])} ab."


# ------------------------------------------------------------------ Dateien

def akte_dir(tenant_id: int) -> Path:
    return pictures.tenant_dir(tenant_id) / "personalakte"


def _safe(path: Path, tenant_id: int) -> Path:
    base = akte_dir(tenant_id).resolve()
    path = path.resolve()
    if base not in path.parents:
        raise FileNotFoundError
    return path


def _store(upload, folder: Path, stem: str, allowed) -> str:
    ext = Path(upload.filename or "").suffix.lower()
    if ext not in allowed:
        return None
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{stem}{ext}"
    with open(folder / name, "wb") as out:
        shutil.copyfileobj(upload.file, out, length=1024 * 1024)
    return name


def save_foto(akte, upload) -> bool:
    folder = akte_dir(akte.tenant_id)
    name = _store(upload, folder, f"foto-{uuid.uuid4().hex[:8]}", pictures.BROWSER_EXTENSIONS)
    if not name:
        return False
    delete_foto(akte)
    akte.foto = name
    return True


def delete_foto(akte):
    if akte.foto:
        path = akte_dir(akte.tenant_id) / akte.foto
        if path.is_file():
            path.unlink()
        akte.foto = None


def foto_path(akte) -> Path:
    if not akte.foto:
        raise FileNotFoundError
    path = _safe(akte_dir(akte.tenant_id) / akte.foto, akte.tenant_id)
    if not path.is_file():
        raise FileNotFoundError
    return path


def save_nachweis(eintrag, upload) -> bool:
    original = Path(upload.filename or "")
    stem = f"{eintrag.id}-{pictures._safe_part(original.stem, 60)}"
    name = _store(upload, akte_dir(eintrag.tenant_id) / "nachweise", stem, NACHWEIS_EXTENSIONS)
    if not name:
        return False
    delete_nachweis(eintrag)
    eintrag.nachweis = name
    return True


def delete_nachweis(eintrag):
    if eintrag.nachweis:
        path = akte_dir(eintrag.tenant_id) / "nachweise" / eintrag.nachweis
        if path.is_file():
            path.unlink()
        eintrag.nachweis = None


def nachweis_path(eintrag) -> Path:
    if not eintrag.nachweis:
        raise FileNotFoundError
    path = _safe(akte_dir(eintrag.tenant_id) / "nachweise" / eintrag.nachweis, eintrag.tenant_id)
    if not path.is_file():
        raise FileNotFoundError
    return path


# ---------------------------------------------------------------- Migration

def migrate(conn):
    """Name, Geburtsdatum, Feuerwehr und die Lehrgangsdaten aus dem
    Atemschutzpass (bis 1.18) in die Personalakte übernehmen. Wiederholbar:
    übernommene Lehrgangsdaten werden im Pass geleert, eine vorhandene Akte
    wird nicht überschrieben."""
    conn.execute(text(
        "INSERT INTO personalakten (tenant_id, name, geburtsdatum, feuerwehr, erinnerungen)"
        " SELECT p.tenant_id, p.name, p.geburtsdatum, p.feuerwehr, '{}' FROM atemschutz_pass p"
        " WHERE NOT EXISTS (SELECT 1 FROM personalakten a WHERE a.tenant_id = p.tenant_id)"
    ))
    for column, titel in (("agt_lehrgang", AGT_LEHRGANG), ("csa_lehrgang", CSA_LEHRGANG)):
        conn.execute(text(
            f"INSERT INTO akte_eintraege (tenant_id, bereich, titel, datum)"
            f" SELECT tenant_id, 'lehrgang', :titel, {column} FROM atemschutz_pass WHERE {column} IS NOT NULL"
        ), {"titel": titel})
        conn.execute(text(f"UPDATE atemschutz_pass SET {column} = NULL WHERE {column} IS NOT NULL"))
