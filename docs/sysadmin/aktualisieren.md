# Aktualisieren

Im Ordner mit der `docker-compose.yml`:

```bash
docker compose pull && docker compose up -d
```

Wer Signal nutzt, hängt `--profile signal` an beide Befehle:

```bash
docker compose --profile signal pull && docker compose --profile signal up -d
```

Neue Datenbankspalten legt Elite beim Start selbst an; es gibt keine manuellen
Migrationsschritte.

!!! tip "Vorher sichern"
    Lass vor einem Update als Elite-Admin unter Backups **Jetzt sichern** laufen. Dann kannst
    du notfalls auf den alten Stand zurück.

## Feste Version

Standardmäßig läuft das neueste Release (`ELITE_TAG=latest`). Für eine feste Version trägst
du sie in der `.env` ein, z.B. `ELITE_TAG=1.22`, und führst die Befehle oben aus. So geht es
auch zurück auf eine ältere Version, solange die Datenbank zu ihr passt.

## Woher weiß ich, dass es ein Update gibt?

Die App fragt höchstens alle sechs Stunden bei GitHub nach und zeigt dann oben
**Update verfügbar**. Der Elite-Admin sieht auf der Seite „Über Elite“ zusätzlich den Befehl
zum Aktualisieren. Was sich geändert hat, steht dort und im
[Changelog](https://github.com/siliconserver/fire-elite/blob/main/CHANGELOG.md).
