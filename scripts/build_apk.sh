#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 1 ]; then
  echo "Usage: build_apk.sh <app_name> [debug|release]" >&2
  exit 1
fi

APP_NAME="$1"
VARIANT="${2:-debug}"
APP_ROOT="/work/apps/${APP_NAME}"
OUTPUT_DIR="/work/output"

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

if [ "${VARIANT}" = "release" ]; then
  TASK="assembleRelease"
  APK_SRC="${PROJECT_DIR}/app/build/outputs/apk/release/app-release-unsigned.apk"
  APK_DEST="${OUTPUT_DIR}/${APP_NAME}-release-unsigned.apk"
else
  TASK="assembleDebug"
  APK_SRC="${PROJECT_DIR}/app/build/outputs/apk/debug/app-debug.apk"
  APK_DEST="${OUTPUT_DIR}/${APP_NAME}-debug.apk"
fi

echo "==> Building ${APP_NAME} (${TASK}) from ${PROJECT_DIR}..."
gradle "${TASK}" --no-daemon --stacktrace

if [ ! -f "${APK_SRC}" ]; then
  echo "Error: Build succeeded but expected APK was not found at ${APK_SRC}" >&2
  exit 1
fi

cp "${APK_SRC}" "${APK_DEST}"
echo "==> Done! Installable APK ready at: workspace/output/$(basename "${APK_DEST}")"
