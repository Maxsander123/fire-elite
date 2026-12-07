# Telegram und Signal

Zusätzlich zur E-Mail kann jede Person Wochenreport, Erinnerungen und Jahresrückblick per
Telegram oder Signal bekommen. Ein Kanal, für den in der `.env` nichts eingetragen ist, ist
ausgeschaltet und erscheint im Profil ausgegraut. Nach jeder Änderung: `docker compose up -d`.

## Telegram

1. In Telegram den [@BotFather](https://t.me/BotFather) öffnen, `/newbot` schicken und Name und
   Benutzername für den Bot vergeben.
2. Den Token in die `.env` eintragen:
   ```
   TELEGRAM_BOT_TOKEN=123456789:ABC...
   ```
3. Jede Person verbindet sich im [Profil](../benutzer/profil.md#benachrichtigungen).

## Signal

Signal hat keine offizielle Schnittstelle. Elite nutzt dafür
[signal-cli-rest-api](https://github.com/bbernhard/signal-cli-rest-api); der Container ist in
der `docker-compose.yml` vorbereitet und startet nur mit dem Profil `signal`.

1. Signal-Container starten:
   ```bash
   docker compose --profile signal up -d
   ```
2. Ein Signal-Konto als Absender verknüpfen: auf dem Server
   `http://localhost:8087/v1/qrcodelink?device_name=fire-elite` öffnen (oder per SSH-Tunnel,
   der Port ist nur lokal erreichbar) und den QR-Code in der Signal-App unter
   **Einstellungen → Verknüpfte Geräte** scannen. Wer nicht die eigene Nummer nehmen will,
   verknüpft ein Zweithandy oder eine eigene Signal-Nummer.
3. In der `.env` eintragen und neu starten:
   ```
   SIGNAL_API_URL=http://signal:8080
   SIGNAL_NUMBER=+491701234567
   ```
   ```bash
   docker compose --profile signal up -d
   ```
   `--profile signal` gehört ab jetzt auch zu jedem Update.
4. Jede Person trägt im Profil ihre Handynummer ein und schaltet Signal ein.
