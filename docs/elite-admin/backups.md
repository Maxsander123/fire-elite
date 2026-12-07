# Backups

Das Backup sichert **alle Mandanten zusammen**: die ganze Datenbank und alle
Erinnerungsbilder, als `.tar`-Datei unter `./data/backups` auf dem Server.

## Zeitplan

- **Backup (täglich)**: Uhrzeit in deutscher Zeit, Standard 03:00.
- **Backups aufbewahren**: so viele Backups bleiben liegen, ältere werden gelöscht.

**Jetzt sichern** legt sofort ein zusätzliches Backup an, z.B. vor einem Update.

## Download, Wiederherstellen, Löschen

- **Download** lädt die Datei herunter. Lege regelmäßig eine Kopie **außerhalb** des Servers
  ab; ein Backup auf derselben Platte hilft nicht, wenn die Platte ausfällt.
- **Wiederherstellen** ersetzt **alle** Daten **aller** Mandanten und alle Bilder durch den
  Stand des Backups. Alles, was danach eingetragen wurde, ist weg. Elite fragt vorher nach.
- **Löschen** entfernt die Datei.

Ältere Backups aus der Zeit vor Version 1.14 enthalten keine Bilder; das steht in der Liste
dabei.

Mandanten können zusätzlich selbst ihre Einsätze als CSV und ihre Bilder als Archiv
herunterladen (Einstellungen → Datensicherung). Zur Sicherung auf Dateiebene siehe
[Daten und Backups](../sysadmin/daten.md).
