"""Adresssuche für die Einsatzkarte (Issue #35) über OSM Nominatim.

Läuft über den Server und nur auf Knopfdruck, wie es die Nutzungsregeln von
Nominatim verlangen: eigener User-Agent, höchstens eine Anfrage pro Sekunde,
keine Suche beim Tippen. https://operations.osmfoundation.org/policies/nominatim/
"""
import json
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

import updates

URL = "https://nominatim.openstreetmap.org/search"
_lock = threading.Lock()
_last = 0.0


def search(query: str, app_version: str):
    """Liefert {"lat", "lon", "name"} oder None, wenn nichts gefunden wurde."""
    global _last
    query = (query or "").strip()
    if not query:
        return None
    params = urllib.parse.urlencode({
        "q": query, "format": "jsonv2", "limit": 1, "accept-language": "de",
    })
    req = urllib.request.Request(
        f"{URL}?{params}",
        headers={"User-Agent": f"fire-elite/{app_version} (+https://github.com/{updates.REPO})"},
    )
    with _lock:  # höchstens 1 Anfrage pro Sekunde für den ganzen Server
        wait = 1.0 - (time.time() - _last)
        if wait > 0:
            time.sleep(wait)
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                results = json.loads(resp.read().decode("utf-8"))
        finally:
            _last = time.time()
    if not results:
        return None
    r = results[0]
    return {"lat": float(r["lat"]), "lon": float(r["lon"]), "name": r.get("display_name", "")}
