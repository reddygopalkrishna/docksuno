"""Start/stop the local prototype as a unit, preserving Firestore on shutdown."""
from pathlib import Path
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
children: list[subprocess.Popen] = []
logfiles = []
emulator_started = False


def ready(url: str, process: subprocess.Popen):
    for _ in range(60):
        if process.poll() is not None:
            raise RuntimeError(f"Service exited; inspect {ROOT / '.local/logs'}")
        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                if response.status < 400:
                    return
        except Exception:
            time.sleep(0.5)
    raise RuntimeError(f"Service did not become ready: {url}")


def start(command: list[str], name: str, env: dict):
    log = (ROOT / '.local/logs' / f'{name}.log').open('a')
    logfiles.append(log)
    process = subprocess.Popen(command, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    children.append(process)
    return process


def interrupted(signum, frame):
    raise KeyboardInterrupt


try:
    for port in (8000, 5173):
        with socket.socket() as sock:
            if sock.connect_ex(('127.0.0.1', port)) == 0:
                raise RuntimeError(f"Port {port} is already in use. Stop the existing DockSuno process before starting another.")
    (ROOT / '.local/logs').mkdir(parents=True, exist_ok=True)
    (ROOT / '.local/firestore').mkdir(parents=True, exist_ok=True)
    subprocess.run(['uv', 'sync', '--project', 'backend', '--python', '3.12', '--frozen'], check=True)
    subprocess.run(['npm', '--prefix', 'frontend', 'ci'], check=True)
    subprocess.run(['docker', 'compose', 'up', '-d', '--wait', 'firestore'], check=True)
    emulator_started = True
    signal.signal(signal.SIGTERM, interrupted)
    env = {**os.environ, 'DOCKSUNO_MODE': 'local', 'GOOGLE_CLOUD_PROJECT': 'demo-docksuno', 'FIRESTORE_EMULATOR_HOST': '127.0.0.1:8085'}
    env_args = ['--env-file', '.env'] if (ROOT / '.env').exists() else []
    api = start(['uv', 'run', *env_args, '--project', 'backend', 'uvicorn', 'docksuno.main:app', '--app-dir', 'backend', '--host', '127.0.0.1', '--port', '8000'], 'api', env)
    ready('http://127.0.0.1:8000/api/health', api)
    ui = start(['npm', '--prefix', 'frontend', 'run', 'dev', '--', '--host', '127.0.0.1', '--port', '5173', '--strictPort'], 'frontend', env)
    ready('http://127.0.0.1:5173', ui)
    print('DockSuno is ready: http://localhost:5173', flush=True)
    print('Local warehouse sandbox. Ctrl+C stops services and exports Firestore.', flush=True)
    while all(process.poll() is None for process in children):
        time.sleep(0.5)
    raise RuntimeError(f'A service exited. Inspect {ROOT / ".local/logs"}')
except KeyboardInterrupt:
    print('\nStopping DockSuno and saving local records…', flush=True)
except Exception as error:
    print(str(error), file=sys.stderr)
    sys.exit(1)
finally:
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    for process in reversed(children):
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    for process in children:
        try:
            process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
    if emulator_started:
        subprocess.run(['docker', 'compose', 'stop', 'firestore'], check=False)
    for log in logfiles:
        log.close()
