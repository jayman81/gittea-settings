# Modularer Medienserver (Jellyfin)

Dieser Server behält den **laufenden Jellyfin** auf Port **8096**. Emby wird nicht gestartet. Bestehende Filme, Serien, Downloads und Fotos bleiben erhalten.

Die Website zeigt Jellyfin, weil der Container `jellyfin` Port 8096 belegt. Die Compose-Datei unter `~/docker-emby` ist nicht der laufende Medienserver.

Andere Container auf dem Host (Home Assistant, Gitea, Portainer, n8n, WordPress, …) gehören nicht zu diesem Stack und bleiben unangetastet.

## Dienste

| Dienst | Rolle | Bekannte Ports |
| --- | --- | --- |
| Jellyfin | Filme, Serien, Zeichentrick | 8096 |
| tinyMediaManager | Metadaten für Filme/Serien | 8112 (Web), 5900 (VNC) |
| qBittorrent | Downloads | 8080, 6881 |
| Piwigo (`piwi_app` + `piwi_db`) | Fotos | 9980 |

Die genauen Volume-Pfade stehen erst nach `docker inspect` fest. Diese Pfade werden **nicht geraten**.

## Wichtige Regeln

- Jellyfin nicht stoppen, außer ein Ordner wird bewusst ergänzt und der Container danach mit denselben Mounts neu erzeugt.
- Emby nicht starten: Emby und Jellyfin nutzen beide 8096.
- Niemals `docker compose down -v` verwenden. `-v` löscht Volumes.
- `generated/` und `inspect-output/` nicht ins Git legen. Dort können Passwörter stehen.
- Compose erst starten, wenn die erzeugten Mounts mit dem Inspect übereinstimmen.

## Ablauf auf Ubuntu

Im Verzeichnis dieses Projekts:

```bash
chmod +x scripts/*.sh scripts/*.py
./scripts/inspect-media-stack.sh
python3 ./scripts/generate-from-inspect.py
python3 ./scripts/pruefe-mounts.py
```

Diese drei Befehle lesen nur. Sie ändern keine Container.

Danach die Dateien prüfen:

```bash
cat inspect-output/port-8096.txt
cat inspect-output/*.summary.txt
cat generated/jellyfin.yml
```

Port 8096 muss weiterhin `jellyfin` gehören.

## Später Filme oder Fotos ergänzen

Siehe [docs/ordner-hinzufuegen.md](docs/ordner-hinzufuegen.md).

Kurz:

1. Neuen Ordner auf dem Host anlegen, bestehende Ordner unverändert lassen.
2. Den neuen Pfad in `compose/extra-libraries.yml` eintragen.
3. Nur den betroffenen Dienst neu erzeugen, zum Beispiel `docker compose up -d jellyfin`.
4. In Jellyfin bzw. Piwigo die neue Bibliothek bzw. das neue Album hinzufügen.

Bestehende Bibliotheken bleiben, weil Config-Volumes und alte Mounts dieselben bleiben.

## Dokumentation

- [Diagnose Jellyfin statt Emby](docs/diagnose.md)
- [Bestehenden Stack übernehmen](docs/uebernahme.md)
- [Neuen Ordner hinzufügen](docs/ordner-hinzufuegen.md)
- [Admin-Zugang](docs/admin.md)

## Bekannte Medienpfade aus der ungenutzten Emby-Compose

Diese Host-Pfade stammen aus `~/docker-emby/docker-compose.yml`. Ob Jellyfin dieselben Pfade nutzt, zeigt erst der Inspect:

- `/media/4TB/Movies_OV`
- `/media/4TB/Filme_DE`
- `/media/4TB/Series`
- `/media/4TB/Zeichentrick`
- `/opt/emby/config` (Emby-Config, nicht Jellyfin)
