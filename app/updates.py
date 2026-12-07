"""Versionen und Update-Prüfung über GitHub (Issue #36).

Holt höchstens alle 6 Stunden die Releases und die letzten Commits des
Repositorys von GitHub (ohne Anmeldung, GitHub erlaubt 60 Anfragen pro Stunde
und IP, ein Abruf braucht 4) und ordnet jeden Commit seiner Version zu. Die
Releases legt .github/workflows/release.yml automatisch an, ihr Ziel-Commit ist
der Merge auf main.

Ist GitHub nicht erreichbar, zeigt die About-Seite den eingebauten Changelog.
"""
import json
import logging
import os
import re
import threading
import time
import urllib.error
import urllib.request

logger = logging.getLogger("updates")

REPO = os.environ.get("GITHUB_REPO", "siliconserver/fire-elite")
API = "https://api.github.com"
CACHE_SECONDS = 6 * 3600
COMMIT_PAGES = 3  # je 100 Commits

_lock = threading.Lock()
_cache = {"fetched_at": 0.0, "data": None, "error": None}


def version_tuple(v: str):
    return tuple(int(x) for x in re.findall(r"\d+", v or "")) or (0,)


def _get(path: str, app_version: str):
    req = urllib.request.Request(
        f"{API}{path}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": f"fire-elite/{app_version} (+https://github.com/{REPO})",
        },
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _fetch(app_version: str) -> dict:
    releases = _get(f"/repos/{REPO}/releases?per_page=100", app_version)
    releases = [r for r in releases if not r.get("draft")]
    commits = []
    for page in range(1, COMMIT_PAGES + 1):
        batch = _get(f"/repos/{REPO}/commits?sha=main&per_page=100&page={page}", app_version)
        commits.extend(batch)
        if len(batch) < 100:
            break

    target = {r["target_commitish"]: r for r in releases}
    versions = []
    by_tag = {}
    for r in releases:
        v = {
            "version": r["tag_name"].lstrip("v"),
            "tag": r["tag_name"],
            "date": (r.get("published_at") or "")[:10],
            "url": r["html_url"],
            "items": [line[2:].strip() for line in (r.get("body") or "").splitlines() if line.startswith("- ")],
            "commits": [],
        }
        versions.append(v)
        by_tag[r["tag_name"]] = v
    versions.sort(key=lambda v: version_tuple(v["version"]), reverse=True)

    # Commits laufen neueste zuerst. Alles vor dem ersten Release-Commit ist
    # noch unveröffentlicht, danach gehört jeder Commit zum zuletzt gesehenen Release.
    unreleased = []
    current = None
    for c in commits:
        if c["sha"] in target:
            current = by_tag[target[c["sha"]]["tag_name"]]
        entry = {
            "sha": c["sha"][:7],
            "url": c["html_url"],
            "message": (c["commit"]["message"] or "").splitlines()[0],
            "date": (c["commit"]["committer"] or {}).get("date", "")[:10],
            "merge": len(c.get("parents") or []) > 1,
        }
        (current["commits"] if current else unreleased).append(entry)

    latest = versions[0]["version"] if versions else None
    return {"versions": versions, "unreleased": unreleased, "latest": latest}


def refresh(app_version: str, force: bool = False):
    """Lädt neu, wenn der Cache älter als 6 Stunden ist. Fehler werden
    gemerkt, der letzte gute Stand bleibt erhalten."""
    with _lock:
        if not force and time.time() - _cache["fetched_at"] < CACHE_SECONDS:
            return
        _cache["fetched_at"] = time.time()  # auch bei Fehlern erst in 6 h wieder
    try:
        data = _fetch(app_version)
        with _lock:
            _cache["data"] = data
            _cache["error"] = None
        logger.info("Versionen von GitHub geladen, neueste: %s", data["latest"])
    except (urllib.error.URLError, OSError, ValueError, KeyError) as exc:
        with _lock:
            _cache["error"] = str(exc)
        logger.warning("Update-Prüfung fehlgeschlagen: %s", exc)


def refresh_in_background(app_version: str):
    threading.Thread(target=refresh, args=(app_version,), daemon=True).start()


def status(app_version: str) -> dict:
    """Für Templates: installierte und neueste Version, ob ein Update da ist.
    Stößt bei veraltetem Cache einen Abruf im Hintergrund an, blockiert nie."""
    if time.time() - _cache["fetched_at"] >= CACHE_SECONDS:
        refresh_in_background(app_version)
    data = _cache["data"]
    latest = data["latest"] if data else None
    return {
        "installed": app_version,
        "latest": latest,
        "update_available": bool(latest) and version_tuple(latest) > version_tuple(app_version),
        "checked_at": _cache["fetched_at"],
        "error": _cache["error"],
        "data": data,
        "repo": REPO,
    }
