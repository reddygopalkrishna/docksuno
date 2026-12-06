#!/usr/bin/env python3
"""Start a loopback-only packaged review sandbox. This does not create a public tunnel."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
NAME = 'docksuno-review'
IMAGE = 'docksuno:review'

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--start', action='store_true')
    parser.add_argument('--build', action='store_true')
    parser.add_argument('--with-wms', action='store_true', help='Opt in to the existing private synthetic Odoo service; never expose its port')
    parser.add_argument('--existing-emulator', action='store_true', help='Require an already-running emulator without creating or restarting it')
    args = parser.parse_args()
    if not args.start:
        print('Preview: optional Docker build, then isolated review_ Firestore emulator data, loopback port18080, public-sandbox guards; no tunnel. Use --start --build.')
        return
    source = dotenv_values(ROOT / '.env')
    allowed = ['GEMINI_API_KEY', 'GOOGLE_API_KEY', 'GEMINI_LIVE_PROVIDER', 'GEMINI_LIVE_MODEL', 'GEMINI_LIVE_API_VERSION']
    env = {key: source[key] for key in allowed if source.get(key)}
    if env.get('GEMINI_LIVE_PROVIDER') != 'developer' or not (env.get('GEMINI_API_KEY') or env.get('GOOGLE_API_KEY')):
        raise SystemExit('Review fallback requires the separately verified server-side Developer API configuration')
    env.update(DOCKSUNO_MODE='local', GOOGLE_CLOUD_PROJECT='demo-docksuno', FIRESTORE_EMULATOR_HOST='firestore:8085',
               DOCKSUNO_COLLECTION_PREFIX='review_', DOCKSUNO_PUBLIC_SANDBOX='1',
               DOCKSUNO_DEV_AUTH='0',
               DOCKSUNO_LIVE_MAX_SESSIONS='2', DOCKSUNO_LIVE_MAX_SECONDS='180')
    wms_mount = []
    if args.with_wms:
        credentials = ROOT / '.local/wms/sync_credentials.json'
        if not credentials.is_file():
            raise SystemExit('Initialize the private WMS first with scripts/start_wms.py')
        # The app runs as UID10001. Keep host traversal private (parent0700),
        # but make only this minimal bind-mounted copy readable in the container.
        container_credentials = credentials.with_name('container_sync_credentials.json')
        if container_credentials.exists():
            container_credentials.chmod(0o600)
        container_credentials.write_bytes(credentials.read_bytes())
        container_credentials.chmod(0o444)
        subprocess.run(['docker','network','inspect','docksuno-wms_default'], check=True, stdout=subprocess.DEVNULL)
        env.update(DOCKSUNO_WMS_ENABLED='1', DOCKSUNO_WMS_URL='http://docksuno-wms-odoo-1:8069', DOCKSUNO_WMS_CREDENTIALS_FILE='/run/secrets/wms.json')
        wms_mount = ['--mount', f'type=bind,src={container_credentials},dst=/run/secrets/wms.json,readonly']
    if any('\n' in value or '\r' in value for value in env.values()):
        raise SystemExit('Invalid multiline environment value')
    if args.existing_emulator:
        emulator = subprocess.run(['docker','compose','ps','--status','running','-q','firestore'], cwd=ROOT, capture_output=True, text=True, check=True)
        if not emulator.stdout.strip():
            raise SystemExit('Existing Firestore emulator is not running; no service was started')
    else:
        subprocess.run(['docker','compose','up','-d','firestore'], cwd=ROOT, check=True)
    if args.build:
        subprocess.run(['docker','build','-t',IMAGE,'.'], cwd=ROOT, check=True)
    existing = subprocess.run(['docker','container','inspect',NAME], capture_output=True)
    if existing.returncode == 0:
        raise SystemExit('Review container already exists; inspect/stop it explicitly before restarting its voice budget')
    with tempfile.NamedTemporaryFile(mode='w', prefix='docksuno-review-', delete=False) as handle:
        path = Path(handle.name)
        os.chmod(path, 0o600)
        handle.write(''.join(f'{key}={value}\n' for key,value in env.items()))
    try:
        subprocess.run(['docker','run','-d','--name',NAME,'--network','docksuno_default',
                        '--publish','127.0.0.1:18080:8080','--read-only','--tmpfs','/tmp:rw,nosuid,size=128m',
                        '--memory','1g','--cpus','1','--pids-limit','128','--cap-drop','ALL',
                        '--security-opt','no-new-privileges','--env-file',str(path),*wms_mount,IMAGE],check=True)
        if args.with_wms:
            subprocess.run(['docker','network','connect','docksuno-wms_default',NAME],check=True)
    finally:
        path.unlink(missing_ok=True)
    print(json.dumps({'url':'http://127.0.0.1:18080','container':NAME,'collection_prefix':'review_',
                      'public_tunnel':False,'voice_budget':'20 starts/process, 2 concurrent, 180 seconds/session',
                      'synthetic_wms_enabled':args.with_wms,
                      'stop':'docker stop docksuno-review'}))

if __name__ == '__main__': main()
