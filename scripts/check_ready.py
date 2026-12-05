"""Bounded readiness check used by local startup; does not change data."""
import sys
import time
import urllib.request

url = sys.argv[1]
for attempt in range(60):
    try:
        with urllib.request.urlopen(url, timeout=2) as response:
            if response.status < 400:
                print(f"Ready: {url}")
                raise SystemExit(0)
    except Exception:
        time.sleep(0.5)
raise SystemExit(f"Service did not become ready: {url}")
