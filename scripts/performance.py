"""Measure loopback analysis and conversion against a running test worker."""
import gzip
import json
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import ProxyHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
BASE = "http://127.0.0.1:8000/api/v1"
NETWORK = build_opener(ProxyHandler({}))


def request(method, path, *, body=None, headers=None):
    return NETWORK.open(Request(BASE + path, data=body, method=method, headers=headers or {}), timeout=15)


def main():
    observations = []
    with tempfile.TemporaryDirectory() as directory:
        fixture = Path(directory) / "fixture.mp4"
        subprocess.run([sys.executable, str(ROOT / "scripts" / "test-media.py"), str(fixture)], check=True)
        sample = fixture.read_bytes()
        for _ in range(3):
            start = time.perf_counter()
            with request("POST", "/uploads", body=sample, headers={"X-Media-Authorized": "true"}) as reply:
                job = json.load(reply)
            analyzed = time.perf_counter()
            status_path = "/jobs/" + job["job_id"]
            auth = {"Authorization": "Bearer " + job["access_token"]}
            payload = json.dumps({"job_id": job["job_id"], "format_id": "mp4-360"}).encode()
            with request("POST", "/download", body=payload, headers={**auth, "Content-Type": "application/json"}):
                pass
            deadline = time.monotonic() + 30
            while True:
                with request("GET", status_path, headers=auth) as reply:
                    state = json.load(reply)
                if state["stage"] == "ready":
                    break
                if state["stage"] == "failed" or time.monotonic() > deadline:
                    raise RuntimeError(state)
                time.sleep(0.025)
            converted = time.perf_counter()
            with request("GET", status_path + "/download", headers=auth) as reply:
                content = reply.read()
            saved = time.perf_counter()
            with request("DELETE", status_path, headers=auth):
                pass
            observations.append({
                "upload_analysis_ms": round(1000 * (analyzed - start), 1),
                "processing_ms": round(1000 * (converted - analyzed), 1),
                "download_ms": round(1000 * (saved - converted), 1),
                "source_bytes": len(sample),
                "output_bytes": len(content),
            })

    static = ROOT / "frontend" / "out"
    assets = {}
    for pattern in ["index.html", "_next/static/**/*.css", "_next/static/**/*.js"]:
        paths = list(static.glob(pattern))
        assets[pattern] = {
            "files": len(paths),
            "raw_bytes": sum(path.stat().st_size for path in paths),
            "gzip_bytes": sum(len(gzip.compress(path.read_bytes())) for path in paths),
        }
    print(json.dumps({
        "runs": observations,
        "median": {key: statistics.median(run[key] for run in observations) for key in observations[0]},
        "static_export_assets": assets,
    }, indent=2))


if __name__ == "__main__":
    main()
