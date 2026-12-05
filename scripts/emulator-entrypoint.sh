#!/bin/sh
set -eu
# Explicitly export before terminating the JVM. The bundled emulator's shutdown
# hook does not reliably persist project data when stopped by Docker signals.
set -- java -Duser.language=en -cp /google-cloud-sdk/platform/cloud-firestore-emulator/cloud-firestore-emulator.jar com.google.cloud.datastore.emulator.firestore.CloudFirestore start --host=0.0.0.0 --port=8085 --database-mode=firestore-native --database-edition=standard --rules=/config/firestore.rules
metadata=$(find /data/export -name '*.overall_export_metadata' -type f 2>/dev/null | head -1 || true)
if [ -n "$metadata" ]; then
  set -- "$@" "--import-data=$metadata"
fi
"$@" &
child=$!
shutdown() {
  trap - TERM INT
  echo 'Exporting DockSuno Firestore before shutdown…'
  curl --fail --silent --show-error --max-time 20 \
    -H 'Content-Type: application/json' \
    -d '{"database":"projects/demo-docksuno/databases/(default)","export_directory":"/data","export_name":"export"}' \
    'http://127.0.0.1:8085/emulator/v1/projects/demo-docksuno:export' || echo 'ERROR: Firestore export failed; inspect logs before relying on saved data.' >&2
  kill -TERM "$child" 2>/dev/null || true
  wait "$child" || true
  exit 0
}
trap shutdown TERM INT
wait "$child"
