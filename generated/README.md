# generated

Dieser Ordner bleibt im Git leer.

Auf dem Ubuntu-Server:

```bash
./scripts/inspect-media-stack.sh
python3 ./scripts/generate-from-inspect.py
```

Die erzeugten Dateien `jellyfin.yml`, `tinymediamanager.yml`, `qbittorrent.yml` und `piwigo.yml` übernehmen Image, Ports, Mounts und Umgebung der laufenden Container.
