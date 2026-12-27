#!/usr/bin/env bash
set -euo pipefail

INSTANCES_DIR=""
SOURCE_NAME=""
TARGET_NAME=""
FORCE=0
DRY_RUN=0

usage() {
  cat <<'EOF'
Usage: clone_isolated_instance.sh --instances-dir <DIR> --source <NAME> --target <NAME> [--force] [--dry-run]

Creates an isolated Minecraft lab instance clone on macOS using APFS Copy-on-Write (cp -c -R)
with rsync fallback. Never modifies the source instance or launcher instances.json.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --instances-dir)
      if [[ $# -lt 2 ]]; then
        echo "[ERROR] Missing value for --instances-dir" >&2
        exit 2
      fi
      INSTANCES_DIR="$2"
      shift 2
      ;;
    --source)
      if [[ $# -lt 2 ]]; then
        echo "[ERROR] Missing value for --source" >&2
        exit 2
      fi
      SOURCE_NAME="$2"
      shift 2
      ;;
    --target)
      if [[ $# -lt 2 ]]; then
        echo "[ERROR] Missing value for --target" >&2
        exit 2
      fi
      TARGET_NAME="$2"
      shift 2
      ;;
    --force)
      FORCE=1
      shift
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "[ERROR] Unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [[ -z "$INSTANCES_DIR" || -z "$SOURCE_NAME" || -z "$TARGET_NAME" ]]; then
  echo "[ERROR] Missing required arguments." >&2
  usage >&2
  exit 2
fi

if [[ "$SOURCE_NAME" == "$TARGET_NAME" ]]; then
  echo "[ERROR] Source and target instance names must differ." >&2
  exit 2
fi

SRC_PATH="${INSTANCES_DIR%/}/${SOURCE_NAME}"
DST_PATH="${INSTANCES_DIR%/}/${TARGET_NAME}"

if [[ ! -d "$SRC_PATH" ]]; then
  echo "[ERROR] Source instance directory not found: $SRC_PATH" >&2
  exit 1
fi

if [[ ! -d "${SRC_PATH}/mods" && ! -f "${SRC_PATH}/options.txt" ]]; then
  echo "[ERROR] Source directory does not look like a Minecraft instance (missing mods/ and options.txt)." >&2
  exit 1
fi

if [[ -e "$DST_PATH" && "$FORCE" -ne 1 ]]; then
  echo "[ERROR] Target already exists: $DST_PATH (pass --force to replace)." >&2
  exit 1
fi

echo "[INFO] Source instance name : $SOURCE_NAME"
echo "[INFO] Target instance name : $TARGET_NAME"

if [[ "$DRY_RUN" -eq 1 ]]; then
  echo "[DRY-RUN] Would clone '$SOURCE_NAME' -> '$TARGET_NAME' using APFS cp -c -R (fallback: rsync -a)."
  echo "[DRY-RUN] Would write isolation marker .oss-lab-marker.json inside target."
  exit 0
fi

if [[ -e "$DST_PATH" && "$FORCE" -eq 1 ]]; then
  echo "[INFO] Removing existing target directory due to --force."
  rm -rf "$DST_PATH"
fi

CLONE_METHOD="apfs-cow"
if cp -c -R "$SRC_PATH" "$DST_PATH" 2>/dev/null; then
  echo "[INFO] Clone completed via APFS Copy-on-Write (cp -c -R)."
else
  echo "[WARN] APFS Copy-on-Write unavailable; falling back to rsync -a."
  CLONE_METHOD="rsync"
  mkdir -p "$DST_PATH"
  rsync -a "${SRC_PATH}/" "${DST_PATH}/"
fi

TS_UTC="$(date -u +"%Y-%m-%dT%H:%M:%SZ")"
cat > "${DST_PATH}/.oss-lab-marker.json" <<EOF
{
  "isolated_lab": true,
  "source_instance_name": "${SOURCE_NAME}",
  "target_instance_name": "${TARGET_NAME}",
  "clone_method": "${CLONE_METHOD}",
  "created_utc": "${TS_UTC}",
  "launcher_registry_modified": false
}
EOF

echo "[OK] Isolated lab instance ready: ${TARGET_NAME} (marker written)."
