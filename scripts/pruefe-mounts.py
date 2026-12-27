#!/usr/bin/env python3
"""Vergleicht generated/*.yml mit inspect-output. Ändert keine Container."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INSPECT_DIR = ROOT / "inspect-output"
GENERATED = ROOT / "generated"

FILES = {
    "jellyfin": GENERATED / "jellyfin.yml",
    "tinymediamanager": GENERATED / "tinymediamanager.yml",
    "qbittorrent": GENERATED / "qbittorrent.yml",
    "piwigo": GENERATED / "piwigo.yml",
}


def classify(name: str, image: str) -> str | None:
    blob = f"{name} {image}".lower()
    if "piwi" in blob and "db" in blob:
        return "piwigo_db"
    if "piwigo" in blob or name.lower() == "piwi_app":
        return "piwigo"
    if "jellyfin" in blob:
        return "jellyfin"
    if "tinymedia" in blob:
        return "tinymediamanager"
    if "qbittorrent" in blob:
        return "qbittorrent"
    return None


def mount_pairs(inspect: dict) -> set[tuple[str, str]]:
    pairs = set()
    for mount in inspect.get("Mounts") or []:
        dest = mount.get("Destination")
        src = mount.get("Name") if mount.get("Type") == "volume" else mount.get("Source")
        src = src or mount.get("Source") or mount.get("Name")
        if src and dest:
            pairs.add((src, dest))
    return pairs


def yaml_volume_pairs(text: str) -> set[tuple[str, str]]:
    pairs = set()
    in_volumes = False
    for raw in text.splitlines():
        line = raw.rstrip()
        if line.startswith("    volumes:"):
            in_volumes = True
            continue
        if in_volumes:
            if line.startswith("      - "):
                item = line[8:].strip().strip('"')
                parts = item.split(":")
                if len(parts) >= 2:
                    pairs.add((parts[0], parts[1]))
            elif line.startswith("    ") or line.startswith("services:") or line.startswith("volumes:"):
                in_volumes = False
    return pairs


def main() -> int:
    listing = INSPECT_DIR / "containers.txt"
    if not listing.exists():
        print("inspect-output/containers.txt fehlt. Zuerst inspect ausführen.", file=sys.stderr)
        return 1

    found: dict[str, dict] = {}
    for name in [line.strip() for line in listing.read_text().splitlines() if line.strip()]:
        data = json.loads((INSPECT_DIR / f"{name}.inspect.json").read_text())
        inspect = data[0] if isinstance(data, list) else data
        role = classify(name, inspect.get("Config", {}).get("Image", ""))
        if role:
            found[role] = inspect

    errors = 0
    for role, path in FILES.items():
        if not path.exists():
            print(f"fehlt: {path}")
            errors += 1
            continue
        expected = set()
        if role in found:
            expected |= mount_pairs(found[role])
        if role == "piwigo" and "piwigo_db" in found:
            expected |= mount_pairs(found["piwigo_db"])
        actual = yaml_volume_pairs(path.read_text())
        missing = expected - actual
        extra = actual - expected
        if missing:
            print(f"{role}: fehlende bestehende Mounts:")
            for src, dest in sorted(missing):
                print(f"  {src} -> {dest}")
            errors += 1
        if extra:
            print(f"{role}: zusätzliche Mounts (nur ok, wenn bewusst neu):")
            for src, dest in sorted(extra):
                print(f"  {src} -> {dest}")
        if not missing:
            print(f"{role}: bestehende Mounts sind enthalten.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
