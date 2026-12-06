"""Erinnerungsbilder zu Einsätzen (Issue #29).

Die Bilder liegen unverändert (nicht verkleinert) im Dateisystem unter
PICTURES_DIR/<Jahr>/<Monat>/<Tag>/<Einsatznummer>-<Stichwort>/, Stichwort ist
der Text aus „Alarmierung“. Der Ordner, in dem die Bilder eines Einsatzes
gerade liegen, steht in einsaetze.bilder_ordner. Ändern sich Nummer, Datum
oder Stichwort (auch durch Verschieben, Einfügen oder Löschen anderer
Einsätze), benennt sync_folders() die Ordner passend um.

Ausgeliefert werden die Bilder nur über eine Route mit Login-Prüfung, nie als
öffentliche statische Dateien.
"""
import logging
import os
import re
import shutil
import uuid
from pathlib import Path
from zoneinfo import ZoneInfo

logger = logging.getLogger("pictures")

PICTURES_DIR = Path(os.environ.get("PICTURES_DIR", "/data/pictures"))
BERLIN = ZoneInfo("Europe/Berlin")

# Gängige Foto-Formate. HEIC/HEIF (iPhone) zeigen nicht alle Browser an, die
# Dateien lassen sich dann aber trotzdem öffnen bzw. herunterladen.
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic", ".heif"}
BROWSER_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp"}


def _safe_part(text: str, max_len: int = 60) -> str:
    """Macht aus beliebigem Text einen Datei-/Ordnernamen ohne Sonderzeichen,
    Umlaute bleiben erhalten."""
    text = re.sub(r"[^\w.\-]+", "_", text.strip(), flags=re.UNICODE)
    text = text.strip("._-")[:max_len].strip("._-")
    return text or "ohne"


def folder_for(einsatz) -> str:
    """Relativer Soll-Ordner eines Einsatzes, z.B. 2026/03/14/42-B2_Wohnung."""
    start = einsatz.start.astimezone(BERLIN)
    return f"{start:%Y/%m/%d}/{einsatz.nummer}-{_safe_part(einsatz.alarmierung or '')}"


def _abs(rel: str) -> Path:
    path = (PICTURES_DIR / rel).resolve()
    if PICTURES_DIR.resolve() not in path.parents:
        raise ValueError("Ungültiger Pfad")
    return path


def _remove_empty_parents(path: Path):
    """Leere Tag-/Monats-/Jahresordner nach Umbenennen oder Löschen aufräumen."""
    root = PICTURES_DIR.resolve()
    parent = path.parent
    while parent != root and root in parent.parents:
        try:
            parent.rmdir()
        except OSError:
            break
        parent = parent.parent


def list_pictures(einsatz):
    """Dateinamen der Bilder eines Einsatzes, sortiert."""
    if not einsatz.bilder_ordner:
        return []
    folder = _abs(einsatz.bilder_ordner)
    if not folder.is_dir():
        return []
    return [
        {"name": f.name, "browser": f.suffix.lower() in BROWSER_EXTENSIONS}
        for f in sorted(folder.iterdir())
        if f.is_file() and f.suffix.lower() in ALLOWED_EXTENSIONS
    ]


def picture_path(einsatz, filename: str) -> Path:
    if not einsatz.bilder_ordner or "/" in filename or "\\" in filename:
        raise FileNotFoundError
    path = _abs(einsatz.bilder_ordner) / filename
    if not path.is_file() or path.suffix.lower() not in ALLOWED_EXTENSIONS:
        raise FileNotFoundError
    return path


def save_picture(db, einsatz, upload) -> bool:
    """Speichert eine hochgeladene Datei unverändert. False bei falschem Dateityp."""
    original = Path(upload.filename or "")
    ext = original.suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        return False

    if not einsatz.bilder_ordner:
        einsatz.bilder_ordner = folder_for(einsatz)
        db.commit()
    folder = _abs(einsatz.bilder_ordner)
    folder.mkdir(parents=True, exist_ok=True)

    stem = _safe_part(original.stem, 80)
    target = folder / f"{stem}{ext}"
    n = 2
    while target.exists():
        target = folder / f"{stem}_{n}{ext}"
        n += 1
    with open(target, "wb") as out:
        shutil.copyfileobj(upload.file, out, length=1024 * 1024)
    return True


def delete_picture(einsatz, filename: str):
    path = picture_path(einsatz, filename)
    path.unlink()
    folder = path.parent
    if not any(folder.iterdir()):
        folder.rmdir()
        _remove_empty_parents(folder)


def delete_folder(einsatz):
    """Beim Löschen eines Einsatzes: seine Bilder mit löschen."""
    if not einsatz.bilder_ordner:
        return
    folder = _abs(einsatz.bilder_ordner)
    if folder.is_dir():
        shutil.rmtree(folder)
        _remove_empty_parents(folder)


def sync_folders(db):
    """Benennt die Bildordner aller Einsätze um, deren Nummer, Datum oder
    Stichwort sich geändert hat. Zweistufig über temporäre Namen, damit beim
    Nachrücken (42 -> 43, 43 -> 44 …) kein Ordner einen anderen überschreibt."""
    import models  # hier importiert, damit crud.py dieses Modul ohne Zyklus nutzen kann

    rows = db.query(models.Einsatz).filter(models.Einsatz.bilder_ordner.isnot(None)).all()
    moves = []
    for e in rows:
        target = folder_for(e)
        if e.bilder_ordner != target:
            moves.append((e, target))
    if not moves:
        return

    staged = []
    for e, target in moves:
        src = _abs(e.bilder_ordner)
        if not src.is_dir():
            # Ordner fehlt (z.B. nach Restore ohne Bilder): nur den Verweis anpassen
            e.bilder_ordner = target
            continue
        tmp = PICTURES_DIR / f".umbenennen-{uuid.uuid4().hex}"
        src.rename(tmp)
        _remove_empty_parents(src)
        staged.append((e, tmp, target))

    for e, tmp, target in staged:
        dst = _abs(target)
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.exists():
            # sollte nicht vorkommen; dann Bilder zusammenführen statt überschreiben
            for f in tmp.iterdir():
                name = f.name
                while (dst / name).exists():
                    name = f"{f.stem}_{uuid.uuid4().hex[:6]}{f.suffix}"
                f.rename(dst / name)
            tmp.rmdir()
        else:
            tmp.rename(dst)
        e.bilder_ordner = target
        logger.info(f"Bildordner umbenannt: {target}")
    db.commit()
