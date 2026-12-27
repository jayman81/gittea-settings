# Diagnose: Website zeigt Jellyfin statt Emby

## Befund

Auf dem Ubuntu-Host läuft:

- Container `jellyfin` mit Image `jellyfin/jellyfin:latest`
- Status: seit etwa zwei Monaten aktiv, healthy
- Port: `0.0.0.0:8096->8096/tcp`

Es läuft **kein** Container `embyserver`.

Deshalb liefert `http://<server>:8096` die Jellyfin-Oberfläche. Emby und Jellyfin verwenden beide standardmäßig Port 8096 und 8920.

Die Datei `~/docker-emby/docker-compose.yml` beschreibt Emby, ist aber nicht der aktuell laufende Medienserver.

## Auf dem Server bestätigen

Diese Befehle nur lesen:

```bash
docker ps --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}'
sudo ss -lntp | grep -E ':8096|:8920'
docker ps --format '{{.Names}} {{.Ports}}' | grep 8096
docker inspect jellyfin --format '{{.Name}} {{.Config.Image}} {{json .NetworkSettings.Ports}}'
```

Erwartung:

- `jellyfin` erscheint in `docker ps`
- `embyserver` erscheint nicht
- Port 8096 gehört zu `jellyfin`

Zusätzlich die Mounts lesen, ohne etwas zu ändern:

```bash
docker inspect jellyfin --format '{{range .Mounts}}{{.Source}} -> {{.Destination}}{{println}}{{end}}'
docker inspect piwi_app --format '{{range .Mounts}}{{.Source}} -> {{.Destination}}{{println}}{{end}}'
docker inspect piwi_db --format '{{range .Mounts}}{{.Source}} -> {{.Destination}}{{println}}{{end}}'
```

Die Namen von tinyMediaManager und qBittorrent stehen in `docker ps`.

## Was bewusst nicht passiert

- Jellyfin wird nicht gestoppt.
- Emby wird nicht gestartet.
- Es wird nicht auf Emby umgestellt.
