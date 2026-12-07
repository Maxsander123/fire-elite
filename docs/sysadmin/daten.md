# Daten und Backups

Alles liegt im Ordner `data/` neben der `docker-compose.yml`:

```
data/
  postgres/   # die Datenbank
  backups/    # tägliche und manuelle Backups (.tar mit Datenbank und Bildern)
  pictures/   # Bilder, je Mandant unter mandant-<id>/...
  signal/     # nur bei Signal: das verknüpfte Signal-Konto
```

## Backups

Die App sichert täglich Datenbank und Bilder nach `data/backups/`. Zeitpunkt und Anzahl stellt
der [Elite-Admin](../elite-admin/backups.md) ein. Kopiere diesen Ordner regelmäßig auf ein
anderes Gerät, z.B. per `rsync`, Restic oder Borg:

```bash
rsync -a /pfad/zu/fire-elite/data/backups/ backupserver:/sicherung/fire-elite/
```

Gesichert werden sollte außerdem die `.env`. Ohne den alten `SECRET_KEY` sind nach einem Umzug
nur alle abgemeldet; ohne Datenbankpasswort startet der Stack nicht.

## Wiederherstellen

Am einfachsten in der App als Elite-Admin unter **Backups → Wiederherstellen**. Liegt das
Backup nur als Datei vor, kopiere es nach `data/backups/`; dann erscheint es in der Liste.

## Umzug auf einen anderen Server

1. `docker compose down`
2. Den ganzen Ordner inklusive `data/` und `.env` kopieren.
3. Auf dem neuen Server `docker compose up -d`.
