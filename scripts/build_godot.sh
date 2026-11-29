#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 1 ]; then
  echo "Usage: build_godot.sh <game_name> [debug|release|aab|playstore]" >&2
  exit 1
fi

GAME_NAME="$1"
VARIANT="${2:-debug}"
PROJECT_DIR="/work/apps/${GAME_NAME}"
OUTPUT_DIR="/work/output"
KEYS_DIR="/work/keys"

if [ ! -f "${PROJECT_DIR}/project.godot" ]; then
  echo "Error: Godot 4 project not found at workspace/apps/${GAME_NAME}/project.godot" >&2
  exit 1
fi

if [ ! -f "${PROJECT_DIR}/export_presets.cfg" ]; then
  echo "Error: export_presets.cfg missing in workspace/apps/${GAME_NAME}/" >&2
  exit 1
fi

mkdir -p "${OUTPUT_DIR}" /root/.android /root/.config/godot

# Ensure debug keystore exists for Godot debug exports
DEBUG_KS="/root/.android/debug.keystore"
if [ ! -f "${DEBUG_KS}" ]; then
  keytool -genkeypair -v \
    -storetype PKCS12 \
    -keystore "${DEBUG_KS}" \
    -alias androiddebugkey \
    -keyalg RSA \
    -keysize 2048 \
    -validity 10000 \
    -storepass android \
    -keypass android \
    -dname "CN=Android Debug,O=AutoAPK,C=IN" >/dev/null 2>&1
fi

# Configure headless Godot editor settings for Android SDK & JDK
cat > /root/.config/godot/editor_settings-4.tres <<EOF
[gd_resource type="EditorSettings" format=3]

[resource]
export/android/android_sdk_path = "${ANDROID_SDK_ROOT:-/opt/android-sdk}"
export/android/java_sdk_path = "${JAVA_HOME:-/opt/java/openjdk}"
export/android/debug_keystore = "${DEBUG_KS}"
export/android/debug_keystore_user = "androiddebugkey"
export/android/debug_keystore_pass = "android"
EOF

# Import project resources headlessly before exporting
echo "==> Importing Godot resources for ${GAME_NAME}..."
godot --headless --path "${PROJECT_DIR}" --import --quit || true

run_16kb_check() {
  local artifact="$1"
  if command -v python3 >/dev/null 2>&1 && [ -f "/app/scripts/check_16kb.py" ]; then
    echo "==> Running 16 KB page-size alignment check on $(basename "${artifact}")..."
    python3 /app/scripts/check_16kb.py "${artifact}"
  fi
}

export_signed() {
  local preset="$1"
  local out_file="$2"
  /app/scripts/create_keystore.sh "${GAME_NAME}"
  local props="${KEYS_DIR}/${GAME_NAME}-signing.properties"
  local store_file store_pass key_alias
  store_file="$(grep '^storeFile=' "${props}" | cut -d'=' -f2-)"
  store_pass="$(grep '^storePassword=' "${props}" | cut -d'=' -f2-)"
  key_alias="$(grep '^keyAlias=' "${props}" | cut -d'=' -f2-)"

  # Inject keystore settings into a temporary backup-restored export_presets.cfg so secrets never persist in project files
  local orig_cfg="${PROJECT_DIR}/export_presets.cfg"
  local backup_cfg="/tmp/${GAME_NAME}-export_presets.cfg.bak"
  cp "${orig_cfg}" "${backup_cfg}"
  trap 'mv -f "${backup_cfg}" "${orig_cfg}" 2>/dev/null || true' RETURN

  python3 - "${orig_cfg}" "${store_file}" "${key_alias}" "${store_pass}" <<'PY'
import re, sys
from pathlib import Path
cfg_path, ks, alias, pwd = sys.argv[1:5]
text = Path(cfg_path).read_text(encoding="utf-8")
text = re.sub(r'keystore/release=".*"', f'keystore/release="{ks}"', text)
text = re.sub(r'keystore/release_user=".*"', f'keystore/release_user="{alias}"', text)
text = re.sub(r'keystore/release_password=".*"', f'keystore/release_password="{pwd}"', text)
Path(cfg_path).write_text(text, encoding="utf-8")
PY

  echo "==> Exporting Godot preset '${preset}' to $(basename "${out_file}")..."
  godot --headless --path "${PROJECT_DIR}" --export-release "${preset}" "${out_file}"
  [ -s "${out_file}" ] || { echo "Error: Export failed — output file missing or empty: ${out_file}" >&2; exit 1; }
  run_16kb_check "${out_file}"
}

case "${VARIANT}" in
  debug)
    APK_DEST="${OUTPUT_DIR}/${GAME_NAME}-debug.apk"
    echo "==> Exporting Godot debug APK for ${GAME_NAME}..."
    godot --headless --path "${PROJECT_DIR}" --export-debug "Android APK" "${APK_DEST}"
    [ -s "${APK_DEST}" ] || { echo "Error: Debug APK export failed" >&2; exit 1; }
    echo "==> Done! Godot debug APK ready at: workspace/output/$(basename "${APK_DEST}")"
    ;;

  release)
    export_signed "Android APK" "${OUTPUT_DIR}/${GAME_NAME}-release.apk"
    echo "==> Done! Godot signed release APK ready at: workspace/output/${GAME_NAME}-release.apk"
    ;;

  aab)
    export_signed "Android AAB" "${OUTPUT_DIR}/${GAME_NAME}-release.aab"
    echo "==> Done! Godot signed Play Store AAB ready at: workspace/output/${GAME_NAME}-release.aab"
    ;;

  playstore)
    export_signed "Android APK" "${OUTPUT_DIR}/${GAME_NAME}-release.apk"
    export_signed "Android AAB" "${OUTPUT_DIR}/${GAME_NAME}-release.aab"
    echo "==> Done! Godot Play Store artifacts ready:"
    echo "    - Signed APK: workspace/output/${GAME_NAME}-release.apk"
    echo "    - Signed AAB: workspace/output/${GAME_NAME}-release.aab"
    ;;

  *)
    echo "Error: Unknown variant '${VARIANT}'. Use: debug | release | aab | playstore" >&2
    exit 1
    ;;
esac
