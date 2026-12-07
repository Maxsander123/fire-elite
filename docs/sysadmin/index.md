# Server-Betrieb: Installation

Dieser Teil richtet sich an alle, die den Container betreiben. Fire Elite läuft als
Docker-Compose-Stack aus zwei Containern: der App (`ghcr.io/siliconserver/fire-elite`) und
einer PostgreSQL-Datenbank. Optional kommt ein Signal-Container dazu.

## Voraussetzungen

- Ein Linux-Server, Raspberry Pi (64 Bit) oder NAS mit
  [Docker](https://docs.docker.com/engine/install/) und Docker Compose
- Für den Zugriff von unterwegs: eine Domain und ein Reverse-Proxy mit HTTPS, siehe
  [Reverse-Proxy und HTTPS](reverse-proxy.md)

## Installieren

1. Die aktuelle Version unter
   [Releases](https://github.com/siliconserver/fire-elite/releases/latest) laden und auf dem
   Server entpacken. Gebraucht werden nur `docker-compose.yml` und `.env.example`.
2. Einstellungen anlegen und anpassen, siehe [Konfiguration](konfiguration.md):
   ```bash
   cp .env.example .env
   nano .env
   ```
3. Starten:
   ```bash
   docker compose pull
   docker compose up -d
   ```
4. Im Browser `http://<server>:8086` öffnen. Mit `ADMIN_USERNAME`/`ADMIN_PASSWORD` meldest du
   dich als Admin des ersten Mandanten an, mit `ELITE_ADMIN_USERNAME`/`ELITE_ADMIN_PASSWORD`
   als [Elite-Admin](../elite-admin/index.md).

Beide Zugänge werden beim ersten Start angelegt. Ändere die Passwörter danach in der App
im Profil; spätere Änderungen in der `.env` wirken nicht mehr auf bestehende Benutzer.

## Logs und Status

```bash
docker compose ps
docker compose logs -f app
```

## Selbst bauen

Statt das fertige Image zu laden, kannst du aus dem Quellcode bauen:

```bash
git clone https://github.com/siliconserver/fire-elite.git
cd fire-elite
cp .env.example .env
docker compose up -d --build
```

Der Build erzeugt dabei auch diese Doku, die unter `/docs` erreichbar ist.
