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
               DOCKSUNO_OPERATOR_TOKEN='operator-demo', DOCKSUNO_SUPERVISOR_TOKEN='supervisor-demo',
               DOCKSUNO_LIVE_MAX_SESSIONS='2', DOCKSUNO_LIVE_MAX_SECONDS='180')
    if any('\n' in value or '\r' in value for value in env.values()):
        raise SystemExit('Invalid multiline environment value')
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
                        '--security-opt','no-new-privileges','--env-file',str(path),IMAGE],check=True)
    finally:
        path.unlink(missing_ok=True)
    print(json.dumps({'url':'http://127.0.0.1:18080','container':NAME,'collection_prefix':'review_',
                      'public_tunnel':False,'voice_budget':'20 starts/process, 2 concurrent, 180 seconds/session',
                      'stop':'docker stop docksuno-review'}))

if __name__ == '__main__': main()
