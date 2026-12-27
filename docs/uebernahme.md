# Bestehenden Stack übernehmen

Ziel: Jellyfin, tinyMediaManager, qBittorrent und Piwigo behalten ihre Config, Datenbanken und Medien. Neue Ordner kommen später dazu.

## 1. Nur lesen

```bash
cd /pfad/zu/diesem/projekt
chmod +x scripts/*.sh scripts/*.py
./scripts/inspect-media-stack.sh
python3 ./scripts/generate-from-inspect.py
python3 ./scripts/pruefe-mounts.py
```

`inspect-media-stack.sh` schreibt nach `inspect-output/`.
`generate-from-inspect.py` schreibt nach `generated/`.
Beide Ordner bleiben lokal auf dem Server.

## 2. Vergleichen

Für jeden Dienst Host-Pfad **und** Container-Pfad vergleichen:

```bash
cat inspect-output/jellyfin.summary.txt
cat generated/jellyfin.yml
```

Jellyfin-Bibliotheken speichern den **Container-Pfad**. Wenn der Host-Ordner gleich bleibt, der Pfad im Container sich aber ändert, findet Jellyfin die Bibliothek nicht mehr.

Dasselbe gilt für Piwigo (`/gallery`, `/config`) und die Datenbank `piwi_db`.

## 3. Noch nicht neu starten

Solange nur übernommen und dokumentiert wird, die laufenden Container so lassen.

`docker compose up` erst verwenden, wenn ein neuer Ordner ergänzt werden soll. Dann nur den betroffenen Dienst:

```bash
docker compose up -d jellyfin
```

Vorher prüfen, dass `generated/jellyfin.yml` dieselben Mounts enthält wie der Inspect.

## 4. Was nicht angefasst wird

Nicht stoppen, nicht löschen, nicht in diese Compose aufnehmen:

- ollama, piper, whisper
- homeassistant
- openproject, n8n
- portainer, drawio, gitea, wordpress
- alle anderen Container außerhalb von Jellyfin, tinyMediaManager, qBittorrent und Piwigo

Emby unter `~/docker-emby` nicht starten.

## 5. Verboten

```bash
docker compose down -v
docker volume rm ...
docker rm -f jellyfin   # nur wenn derselbe Container sofort mit denselben Mounts neu erzeugt wird
```

`-v` und `volume rm` können Bibliotheken und die Piwigo-Datenbank löschen.
