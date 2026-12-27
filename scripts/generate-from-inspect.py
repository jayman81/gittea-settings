#!/usr/bin/env python3
"""Erzeugt Compose-Dateien aus docker-inspect. Ändert keine laufenden Container."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INSPECT_DIR = ROOT / "inspect-output"
GENERATED = ROOT / "generated"


def run(cmd: list[str]) -> str:
    return subprocess.check_output(cmd, text=True)


def load_inspect(name: str) -> dict:
    path = INSPECT_DIR / f"{name}.inspect.json"
    if path.exists():
        data = json.loads(path.read_text())
        return data[0] if isinstance(data, list) else data
    raw = run(["docker", "inspect", name])
    data = json.loads(raw)
    return data[0]


def list_container_names() -> list[str]:
    listing = INSPECT_DIR / "containers.txt"
    if listing.exists():
        return [line.strip() for line in listing.read_text().splitlines() if line.strip()]
    raw = run(["docker", "ps", "-a", "--format", "{{.Names}}"])
    return [line.strip() for line in raw.splitlines() if line.strip()]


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


def yaml_quote(value: str) -> str:
    if value == "":
        return '""'
    if any(ch in value for ch in ":#{}[],&*?|>!%@`'\"\\"):
        return json.dumps(value)
    if value.lower() in {"true", "false", "null", "yes", "no"}:
        return json.dumps(value)
    return value


def port_bindings(inspect: dict) -> list[str]:
    ports = inspect.get("NetworkSettings", {}).get("Ports") or {}
    host_cfg = inspect.get("HostConfig", {}).get("PortBindings") or {}
    source = host_cfg or ports
    lines: list[str] = []
    for container_port, bindings in source.items():
        if not bindings:
            continue
        for binding in bindings:
            host_ip = binding.get("HostIp") or ""
            host_port = binding.get("HostPort") or ""
            if not host_port:
                continue
            left = (
                f"{host_ip}:{host_port}"
                if host_ip and host_ip not in {"0.0.0.0", "::"}
                else host_port
            )
            lines.append(f"{left}:{container_port}")
    return sorted(set(lines), key=lambda s: s)


def mounts(inspect: dict) -> list[str]:
    lines: list[str] = []
    for mount in inspect.get("Mounts") or []:
        dest = mount.get("Destination")
        if not dest:
            continue
        mode = "ro" if mount.get("RW") is False else "rw"
        mtype = mount.get("Type")
        if mtype == "bind":
            src = mount.get("Source")
        elif mtype == "volume":
            src = mount.get("Name") or mount.get("Source")
        else:
            src = mount.get("Source") or mount.get("Name")
        if not src:
            continue
        lines.append(f"{src}:{dest}:{mode}")
    return lines


def environment(inspect: dict) -> list[str]:
    env = inspect.get("Config", {}).get("Env") or []
    skip_prefixes = ("PATH=", "LANG=", "LANGUAGE=", "LC_", "HOME=", "HOSTNAME=")
    return [item for item in env if not item.startswith(skip_prefixes)]


def devices(inspect: dict) -> list[str]:
    lines = []
    for device in inspect.get("HostConfig", {}).get("Devices") or []:
        host = device.get("PathOnHost")
        dest = device.get("PathInContainer") or host
        perm = device.get("CgroupPermissions") or "rwm"
        if host:
            lines.append(f"{host}:{dest}:{perm}")
    return lines


def extra_hosts(inspect: dict) -> list[str]:
    return list(inspect.get("HostConfig", {}).get("ExtraHosts") or [])


def named_volumes(*inspects: dict) -> list[str]:
    names: list[str] = []
    for inspect in inspects:
        if not inspect:
            continue
        for mount in inspect.get("Mounts") or []:
            if mount.get("Type") == "volume" and mount.get("Name"):
                names.append(mount["Name"])
    return sorted(set(names))


def with_external_volumes(yaml_text: str, names: list[str]) -> str:
    if not names:
        return yaml_text if yaml_text.endswith("\n") else yaml_text + "\n"
    lines = [yaml_text.rstrip(), "", "volumes:"]
    for vol in names:
        lines.append(f"  {vol}:")
        lines.append("    external: true")
    lines.append("")
    return "\n".join(lines)


def render_service(service_name: str, inspect: dict) -> str:
    name = inspect.get("Name", "").lstrip("/")
    image = inspect.get("Config", {}).get("Image")
    restart = inspect.get("HostConfig", {}).get("RestartPolicy", {}).get("Name") or "unless-stopped"
    if restart == "no":
        restart = "unless-stopped"
    network_mode = inspect.get("HostConfig", {}).get("NetworkMode") or "bridge"
    user = inspect.get("Config", {}).get("User") or ""

    lines = [
        "services:",
        f"  {service_name}:",
        f"    image: {yaml_quote(image)}",
        f"    container_name: {yaml_quote(name)}",
        f"    restart: {yaml_quote(restart)}",
    ]
    if user:
        lines.append(f"    user: {yaml_quote(user)}")
    if network_mode == "host":
        lines.append("    network_mode: host")
    elif network_mode not in {"default", "bridge"} and not str(network_mode).startswith(
        ("container:", "bridge")
    ):
        lines.append(f"    network_mode: {yaml_quote(network_mode)}")

    ports = port_bindings(inspect)
    if ports and network_mode != "host":
        lines.append("    ports:")
        for port in ports:
            lines.append(f"      - {yaml_quote(port)}")

    env = environment(inspect)
    if env:
        lines.append("    environment:")
        for item in env:
            lines.append(f"      - {yaml_quote(item)}")

    vols = mounts(inspect)
    if vols:
        lines.append("    volumes:")
        for vol in vols:
            lines.append(f"      - {yaml_quote(vol)}")

    devs = devices(inspect)
    if devs:
        lines.append("    devices:")
        for dev in devs:
            lines.append(f"      - {yaml_quote(dev)}")

    hosts = extra_hosts(inspect)
    if hosts:
        lines.append("    extra_hosts:")
        for host in hosts:
            lines.append(f"      - {yaml_quote(host)}")

    lines.append("")
    return "\n".join(lines)


def render_piwigo(app: dict, db: dict | None) -> str:
    chunks = [render_service("piwigo", app).rstrip(), ""]
    if db is not None:
        db_yaml = render_service("piwigo_db", db)
        db_body = "\n".join(db_yaml.splitlines()[1:])
        chunks.append(db_body)
        chunks.append("")
    return with_external_volumes("\n".join(chunks), named_volumes(app, db or {}))


def main() -> int:
    names = list_container_names()
    found: dict[str, dict] = {}
    for name in names:
        try:
            inspect = load_inspect(name)
        except (subprocess.CalledProcessError, FileNotFoundError, json.JSONDecodeError) as exc:
            print(f"Inspect fehlgeschlagen: {name}: {exc}", file=sys.stderr)
            continue
        image = inspect.get("Config", {}).get("Image", "")
        role = classify(name, image)
        if role:
            found[role] = inspect

    missing = [
        role
        for role in ("jellyfin", "tinymediamanager", "qbittorrent", "piwigo")
        if role not in found
    ]
    if missing:
        print("Diese Dienste wurden nicht gefunden: " + ", ".join(missing), file=sys.stderr)
        print(
            "Zuerst ./scripts/inspect-media-stack.sh ausführen und Containernamen prüfen.",
            file=sys.stderr,
        )
        return 1

    GENERATED.mkdir(parents=True, exist_ok=True)
    (GENERATED / "jellyfin.yml").write_text(
        with_external_volumes(
            render_service("jellyfin", found["jellyfin"]),
            named_volumes(found["jellyfin"]),
        )
    )
    (GENERATED / "tinymediamanager.yml").write_text(
        with_external_volumes(
            render_service("tinymediamanager", found["tinymediamanager"]),
            named_volumes(found["tinymediamanager"]),
        )
    )
    (GENERATED / "qbittorrent.yml").write_text(
        with_external_volumes(
            render_service("qbittorrent", found["qbittorrent"]),
            named_volumes(found["qbittorrent"]),
        )
    )
    (GENERATED / "piwigo.yml").write_text(render_piwigo(found["piwigo"], found.get("piwigo_db")))

    (GENERATED / "README.txt").write_text(
        "Automatisch aus docker inspect erzeugt.\n"
        "Enthält bestehende Mounts, Ports und ggf. Zugangsdaten.\n"
        "Nicht committen. Laufende Container wurden nicht verändert.\n"
    )
    print(f"Compose-Dateien geschrieben nach {GENERATED}")
    print("Laufende Container wurden nicht verändert.")
    print("Als Nächstes Mounts in generated/*.yml mit inspect-output/*.summary.txt vergleichen.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
