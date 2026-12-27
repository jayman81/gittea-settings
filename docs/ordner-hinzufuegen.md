# Neuen Film- oder Foto-Ordner hinzufügen

Bestehende Ordner bleiben. Es wird nur ein zusätzlicher Mount ergänzt.

Voraussetzung: Inspect und Generate wurden ausgeführt, `python3 ./scripts/pruefe-mounts.py` war ohne fehlende Mounts.

## Filme oder Serien

1. Ordner anlegen, bestehende Medien nicht verschieben:

```bash
sudo mkdir -p /media/4TB/Filme_neu
sudo chown -R "$USER":"$USER" /media/4TB/Filme_neu
```

Den tatsächlichen Basis-Pfad aus dem Inspect übernehmen, falls die Medien woanders liegen.

2. `compose/extra-libraries.yml` so setzen, dass Jellyfin **und** tinyMediaManager den neuen Host-Ordner sehen:

```yaml
services:
  jellyfin:
    volumes:
      - /media/4TB/Filme_neu:/media/filme-neu
  tinymediamanager:
    volumes:
      - /media/4TB/Filme_neu:/media/filme-neu
```

Den Container-Pfad `/media/filme-neu` frei wählen. Bereits verwendete Container-Pfade aus `generated/jellyfin.yml` nicht wiederverwenden.

3. Nur diese Dienste neu erzeugen:

```bash
docker compose up -d jellyfin tinymediamanager
```

Jellyfin startet dabei kurz neu. Config und alte Bibliotheken bleiben, weil die bisherigen Mounts in `generated/jellyfin.yml` unverändert sind.

4. In Jellyfin: Dashboard → Bibliotheken → Bibliothek hinzufügen → Ordner `/media/filme-neu`.

5. In tinyMediaManager die neue Quelle ergänzen, falls Metadaten gepflegt werden.

qBittorrent nur anfassen, wenn Downloads künftig direkt in den neuen Ordner sollen. Dann denselben Host-Pfad zusätzlich in `extra-libraries.yml` unter `qbittorrent` eintragen und `docker compose up -d qbittorrent`.

## Fotos

Piwigo bleibt die Foto-Bibliothek.

1. Neuen Foto-Ordner anlegen:

```bash
sudo mkdir -p /media/4TB/Fotos_neu
```

2. In `compose/extra-libraries.yml`:

```yaml
services:
  piwigo:
    volumes:
      - /media/4TB/Fotos_neu:/gallery/fotos-neu
```

3. Nur Piwigo neu erzeugen, die Datenbank nicht:

```bash
docker compose up -d piwigo
```

`piwi_db` nicht neu erzeugen, solange nur ein Foto-Ordner dazukommt.

4. In Piwigo ein Album für den neuen Ordner anlegen bzw. den Sync für `/gallery/fotos-neu` nutzen.

Vorhandene Alben bleiben, weil `/config`, `/gallery` und die Datenbank dieselben Volumes behalten.

## Kontrolle danach

```bash
docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'
docker inspect jellyfin --format '{{range .Mounts}}{{.Source}} -> {{.Destination}}{{println}}{{end}}'
```

Die alten Mounts müssen weiter vorhanden sein. Port 8096 bleibt bei Jellyfin.
