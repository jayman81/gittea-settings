#!/usr/bin/env bash
# Liest den laufenden Medien-Stack. Stoppt, löscht und ändert nichts.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${ROOT}/inspect-output"
mkdir -p "${OUT}"

if ! command -v docker >/dev/null 2>&1; then
  echo "Befehl fehlt: docker" >&2
  exit 1
fi

echo "Schreibe Inspect-Ausgabe nach ${OUT}"

docker ps --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}' | tee "${OUT}/docker-ps.txt"

{
  echo "=== Port 8096 / 8920 ==="
  if command -v ss >/dev/null 2>&1; then
    ss -lntp | grep -E ':8096|:8920' || true
  elif command -v netstat >/dev/null 2>&1; then
    netstat -lntp | grep -E ':8096|:8920' || true
  else
    echo "ss/netstat nicht gefunden"
  fi
  echo
  echo "=== Container zu Port 8096 ==="
  docker ps --format '{{.Names}} {{.Ports}}' | grep 8096 || true
} | tee "${OUT}/port-8096.txt"

mapfile -t ALL < <(docker ps -a --format '{{.Names}}')
SELECTED=()
for name in "${ALL[@]}"; do
  image="$(docker inspect -f '{{.Config.Image}}' "${name}")"
  blob="$(printf '%s %s' "${name}" "${image}" | tr '[:upper:]' '[:lower:]')"
  case "${blob}" in
    *jellyfin*|*tinymedia*|*qbittorrent*|*piwigo*|*piwi_app*|*piwi_db*)
      SELECTED+=("${name}")
      ;;
  esac
done

if [[ ${#SELECTED[@]} -eq 0 ]]; then
  echo "Keine Medien-Container gefunden." | tee "${OUT}/containers.txt"
  exit 1
fi

printf '%s\n' "${SELECTED[@]}" | tee "${OUT}/containers.txt"

for name in "${SELECTED[@]}"; do
  docker inspect "${name}" > "${OUT}/${name}.inspect.json"
  {
    echo "Name: ${name}"
    echo "Image: $(docker inspect -f '{{.Config.Image}}' "${name}")"
    echo "Status: $(docker inspect -f '{{.State.Status}}' "${name}")"
    echo "NetworkMode: $(docker inspect -f '{{.HostConfig.NetworkMode}}' "${name}")"
    echo "Restart: $(docker inspect -f '{{.HostConfig.RestartPolicy.Name}}' "${name}")"
    echo "Ports:"
    docker inspect -f '{{json .NetworkSettings.Ports}}' "${name}"
    echo
    echo "Mounts:"
    docker inspect -f '{{range .Mounts}}{{.Type}} {{.Source}} -> {{.Destination}} rw={{.RW}}{{println}}{{end}}' "${name}"
    echo "Binds:"
    docker inspect -f '{{range .HostConfig.Binds}}{{println .}}{{end}}' "${name}"
  } > "${OUT}/${name}.summary.txt"
  echo "---- ${name} ----"
  cat "${OUT}/${name}.summary.txt"
done

echo
echo "Fertig. Nichts am Server geändert. Als Nächstes: python3 ./scripts/generate-from-inspect.py"
echo "Die Dateien unter inspect-output/ können Passwörter aus Container-Umgebungen enthalten. Nicht committen."
