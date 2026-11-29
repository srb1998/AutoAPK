#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 1 ]; then
  echo "Usage: build_apk.sh <app_name> [debug|release|aab|playstore]" >&2
  exit 1
fi

APP_NAME="$1"
VARIANT="${2:-debug}"
APP_ROOT="/work/apps/${APP_NAME}"
OUTPUT_DIR="/work/output"
KEYS_DIR="/work/keys"

# Support both full-stack layout (workspace/apps/<name>/android) and standalone layout (workspace/apps/<name>)
if [ -d "${APP_ROOT}/android" ] && [ -f "${APP_ROOT}/android/settings.gradle.kts" ]; then
  PROJECT_DIR="${APP_ROOT}/android"
elif [ -d "${APP_ROOT}" ] && [ -f "${APP_ROOT}/settings.gradle.kts" ]; then
  PROJECT_DIR="${APP_ROOT}"
else
  echo "Error: Gradle Android project not found in workspace/apps/${APP_NAME} or workspace/apps/${APP_NAME}/android" >&2
  exit 1
fi

mkdir -p "${OUTPUT_DIR}"
cd "${PROJECT_DIR}"

GRADLE_ARGS=("--no-daemon" "--stacktrace")

load_signing_args() {
  /app/scripts/create_keystore.sh "${APP_NAME}"
  local props="${KEYS_DIR}/${APP_NAME}-signing.properties"
  local store_file store_pass key_alias key_pass
  store_file="$(grep '^storeFile=' "${props}" | cut -d'=' -f2-)"
  store_pass="$(grep '^storePassword=' "${props}" | cut -d'=' -f2-)"
  key_alias="$(grep '^keyAlias=' "${props}" | cut -d'=' -f2-)"
  key_pass="$(grep '^keyPassword=' "${props}" | cut -d'=' -f2-)"

  GRADLE_ARGS+=(
    "-PAUTOAPK_KEYSTORE=${store_file}"
    "-PAUTOAPK_STORE_PASSWORD=${store_pass}"
    "-PAUTOAPK_KEY_ALIAS=${key_alias}"
    "-PAUTOAPK_KEY_PASSWORD=${key_pass}"
  )
}

run_16kb_check() {
  local artifact="$1"
  if command -v python3 >/dev/null 2>&1 && [ -f "/app/scripts/check_16kb.py" ]; then
    echo "==> Running 16 KB page-size alignment check on $(basename "${artifact}")..."
    python3 /app/scripts/check_16kb.py "${artifact}"
  fi
}

case "${VARIANT}" in
  debug)
    echo "==> Building ${APP_NAME} (assembleDebug) from ${PROJECT_DIR}..."
    gradle assembleDebug "${GRADLE_ARGS[@]}"
    APK_SRC="${PROJECT_DIR}/app/build/outputs/apk/debug/app-debug.apk"
    APK_DEST="${OUTPUT_DIR}/${APP_NAME}-debug.apk"
    [ -f "${APK_SRC}" ] || { echo "Error: Expected APK not found at ${APK_SRC}" >&2; exit 1; }
    cp "${APK_SRC}" "${APK_DEST}"
    echo "==> Done! Debug APK ready at: workspace/output/$(basename "${APK_DEST}")"
    ;;

  release)
    load_signing_args
    echo "==> Building ${APP_NAME} (signed assembleRelease + R8) from ${PROJECT_DIR}..."
    gradle assembleRelease "${GRADLE_ARGS[@]}"
    APK_SRC="${PROJECT_DIR}/app/build/outputs/apk/release/app-release.apk"
    [ -f "${APK_SRC}" ] || APK_SRC="${PROJECT_DIR}/app/build/outputs/apk/release/app-release-unsigned.apk"
    [ -f "${APK_SRC}" ] || { echo "Error: Release APK not found" >&2; exit 1; }
    APK_DEST="${OUTPUT_DIR}/${APP_NAME}-release.apk"
    cp "${APK_SRC}" "${APK_DEST}"
    run_16kb_check "${APK_DEST}"
    echo "==> Done! Signed release APK ready at: workspace/output/$(basename "${APK_DEST}")"
    ;;

  aab)
    load_signing_args
    echo "==> Building ${APP_NAME} (signed bundleRelease + R8) from ${PROJECT_DIR}..."
    gradle bundleRelease "${GRADLE_ARGS[@]}"
    AAB_SRC="${PROJECT_DIR}/app/build/outputs/bundle/release/app-release.aab"
    [ -f "${AAB_SRC}" ] || { echo "Error: Release AAB not found at ${AAB_SRC}" >&2; exit 1; }
    AAB_DEST="${OUTPUT_DIR}/${APP_NAME}-release.aab"
    cp "${AAB_SRC}" "${AAB_DEST}"
    run_16kb_check "${AAB_DEST}"
    echo "==> Done! Signed Play Store AAB ready at: workspace/output/$(basename "${AAB_DEST}")"
    ;;

  playstore)
    load_signing_args
    echo "==> Building ${APP_NAME} (signed release APK + Play Store AAB + R8) from ${PROJECT_DIR}..."
    gradle assembleRelease bundleRelease "${GRADLE_ARGS[@]}"
    APK_SRC="${PROJECT_DIR}/app/build/outputs/apk/release/app-release.apk"
    AAB_SRC="${PROJECT_DIR}/app/build/outputs/bundle/release/app-release.aab"
    [ -f "${APK_SRC}" ] || { echo "Error: Signed release APK not found at ${APK_SRC}" >&2; exit 1; }
    [ -f "${AAB_SRC}" ] || { echo "Error: Signed release AAB not found at ${AAB_SRC}" >&2; exit 1; }
    APK_DEST="${OUTPUT_DIR}/${APP_NAME}-release.apk"
    AAB_DEST="${OUTPUT_DIR}/${APP_NAME}-release.aab"
    cp "${APK_SRC}" "${APK_DEST}"
    cp "${AAB_SRC}" "${AAB_DEST}"
    run_16kb_check "${APK_DEST}"
    run_16kb_check "${AAB_DEST}"
    echo "==> Done! Play Store release artifacts ready:"
    echo "    - Signed APK: workspace/output/$(basename "${APK_DEST}")"
    echo "    - Signed AAB: workspace/output/$(basename "${AAB_DEST}")"
    ;;

  *)
    echo "Error: Unknown variant '${VARIANT}'. Use: debug | release | aab | playstore" >&2
    exit 1
    ;;
esac
