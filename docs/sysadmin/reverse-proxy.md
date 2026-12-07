# Reverse-Proxy und HTTPS

Fire Elite spricht selbst nur HTTP. Für den Zugriff aus dem Internet gehört ein
Reverse-Proxy mit HTTPS davor, sonst gehen Passwörter unverschlüsselt durchs Netz. Gib den
Port der App dann nur lokal frei (`127.0.0.1:8086:8000` in der `docker-compose.yml`).

## Caddy

Caddy holt das Zertifikat von Let's Encrypt selbst:

```
elite.beispiel.de {
    reverse_proxy 127.0.0.1:8086
}
```

## nginx

```nginx
server {
    listen 443 ssl http2;
    server_name elite.beispiel.de;

    ssl_certificate     /etc/letsencrypt/live/elite.beispiel.de/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/elite.beispiel.de/privkey.pem;

    # Bilder und Backups können groß sein
    client_max_body_size 200m;

    location / {
        proxy_pass http://127.0.0.1:8086;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 300s;
    }
}
```

`proxy_read_timeout` hilft bei großen Backups und beim Wiederherstellen.

## Traefik, Nginx Proxy Manager & Co.

Ziel ist immer `http://<server>:8086` bzw. bei einem gemeinsamen Docker-Netz `http://app:8000`
im Stack. Achte bei einem gemeinsamen Netz auf den Datenbank-Host `fire-elite-db`, siehe
[Konfiguration](konfiguration.md#datenbank).
