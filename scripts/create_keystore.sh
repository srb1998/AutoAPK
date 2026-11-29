#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 1 ]; then
  echo "Usage: create_keystore.sh <app_name>" >&2
  exit 1
fi

APP_NAME="$1"
KEYS_DIR="/work/keys"
KEYSTORE_PATH="${KEYS_DIR}/${APP_NAME}-upload.jks"
PROPS_PATH="${KEYS_DIR}/${APP_NAME}-signing.properties"

mkdir -p "${KEYS_DIR}"

if [ -f "${KEYSTORE_PATH}" ] && [ -f "${PROPS_PATH}" ]; then
  echo "==> Using existing upload keystore: workspace/keys/${APP_NAME}-upload.jks"
  exit 0
fi

KEY_ALIAS="${AUTOAPK_KEY_ALIAS:-upload}"
if [ -n "${AUTOAPK_STORE_PASSWORD:-}" ]; then
  STORE_PASS="${AUTOAPK_STORE_PASSWORD}"
else
  STORE_PASS="$(tr -dc 'A-Za-z0-9' </dev/urandom | head -c 24 || true)"
  if [ "${#STORE_PASS}" -lt 16 ]; then
    STORE_PASS="AutoAPK$(date +%s)Key98"
  fi
fi
KEY_PASS="${AUTOAPK_KEY_PASSWORD:-${STORE_PASS}}"
DNAME="${AUTOAPK_KEY_DNAME:-CN=${APP_NAME}, OU=AutoAPK, O=AutoAPK, L=Indore, S=MP, C=IN}"

echo "==> Generating new PKCS12 upload keystore for ${APP_NAME}..."
keytool -genkeypair -v \
  -storetype PKCS12 \
  -keystore "${KEYSTORE_PATH}" \
  -alias "${KEY_ALIAS}" \
  -keyalg RSA \
  -keysize 2048 \
  -validity 10000 \
  -storepass "${STORE_PASS}" \
  -keypass "${KEY_PASS}" \
  -dname "${DNAME}" >/dev/null 2>&1

cat > "${PROPS_PATH}" <<EOF
storeFile=${KEYSTORE_PATH}
storePassword=${STORE_PASS}
keyAlias=${KEY_ALIAS}
keyPassword=${KEY_PASS}
EOF

chmod 600 "${KEYSTORE_PATH}" "${PROPS_PATH}"
echo "==> Created local upload keystore: workspace/keys/${APP_NAME}-upload.jks"
echo "    IMPORTANT: Back up workspace/keys/ safely before publishing to Google Play!"
