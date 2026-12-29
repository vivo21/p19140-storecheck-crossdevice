#!/usr/bin/env python3
"""Compare reference and alternative running servers across 10 requests x 3 tiers."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import httpx


PROFILES = {
    "full": {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/132.0.0.0 Safari/537.36",
        "Sec-CH-UA-Mobile": "?0",
        "Sec-CH-UA-Platform": '"Windows"',
    },
    "standard": {
        "User-Agent": "Mozilla/5.0 (iPad; CPU OS 18_0 like Mac OS X) Version/18.0 Mobile/15E148 Safari/604.1",
        "Sec-CH-UA-Mobile": "?0",
        "Sec-CH-UA-Platform": '"Android"',
    },
    "lite": {
        "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) Version/18.0 Mobile/15E148 Safari/604.1",
        "Sec-CH-UA-Mobile": "?1",
        "Sec-CH-UA-Platform": '"Android"',
    },
}

REQUESTS = [
    "/api/inspections?page=1&page_size=20",
    "/api/inspections?page=2&page_size=20",
    "/api/inspections?store_id=ST-001&page=1&page_size=20",
    "/api/inspections?store_id=ST-007&page=2&page_size=20",
    "/api/inspections?category_id=CT-03&page=1&page_size=20",
    "/api/inspections?status=done&page=3&page_size=17",
    "/api/inspections?store_id=ST-018&category_id=CT-05&page=1&page_size=5",
    "/api/inspections?page=30&page_size=20",
    "/api/inspections?page=7&page_size=13",
    "/api/inspections?status=in_progress&store_id=ST-012&page=1&page_size=50",
]


def start_server(workspace: Path, port: int, env: dict[str, str]) -> subprocess.Popen:
    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--app-dir",
            str(workspace / "storecheck"),
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--log-level",
            "warning",
        ],
        cwd=str(workspace),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    deadline = time.time() + 20
    while time.time() < deadline:
        if server.poll() is not None:
            raise RuntimeError(f"server exited on port {port}")
        try:
            if httpx.get(f"http://127.0.0.1:{port}/api/health", timeout=1.5).status_code == 200:
                return server
        except Exception:
            pass
        time.sleep(0.25)
    server.kill()
    raise RuntimeError(f"server did not start on port {port}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ref-workspace", required=True)
    parser.add_argument("--alt-workspace", required=True)
    parser.add_argument("--ref-port", type=int, default=8231)
    parser.add_argument("--alt-port", type=int, default=8232)
    parser.add_argument("--output", default="evidence/equivalence.json")
    args = parser.parse_args()
    if not (os.environ.get("DATABASE_URL") or os.environ.get("STORECHECK_DATABASE_URL")):
        raise SystemExit("DATABASE_URL is required")
    env = os.environ.copy()
    servers: list[subprocess.Popen] = []
    try:
        servers.append(start_server(Path(args.ref_workspace).resolve(), args.ref_port, env))
        servers.append(start_server(Path(args.alt_workspace).resolve(), args.alt_port, env))
        ref_base = f"http://127.0.0.1:{args.ref_port}"
        alt_base = f"http://127.0.0.1:{args.alt_port}"
        results = []
        equal_count = 0
        with httpx.Client(timeout=15) as client:
            for request in REQUESTS:
                for tier, headers in PROFILES.items():
                    ref = client.get(ref_base + request, headers=headers)
                    alt = client.get(alt_base + request, headers=headers)
                    assert ref.status_code == 200 and alt.status_code == 200, (
                        request,
                        tier,
                        ref.status_code,
                        alt.status_code,
                        ref.text[:200],
                        alt.text[:200],
                    )
                    canonical_ref = json.dumps(ref.json(), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
                    canonical_alt = json.dumps(alt.json(), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
                    equal = canonical_ref == canonical_alt
                    equal_count += int(equal)
                    results.append(
                        {
                            "request": request,
                            "tier": tier,
                            "equal": equal,
                            "ref_sha256": hashlib.sha256(canonical_ref.encode("utf-8")).hexdigest(),
                            "alt_sha256": hashlib.sha256(canonical_alt.encode("utf-8")).hexdigest(),
                            "field_count": ref.json()["device"]["field_count"],
                            "vary_equal": ref.headers.get("Vary") == alt.headers.get("Vary"),
                        }
                    )
        report = {
            "description": "10 requests x 3 device tiers, reference middleware vs alternative DI",
            "groups": len(REQUESTS),
            "tiers": list(PROFILES),
            "comparisons": len(results),
            "equal_count": equal_count,
            "all_equal": equal_count == len(results),
            "results": results,
        }
        Path(args.output).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"comparisons": len(results), "equal_count": equal_count, "all_equal": report["all_equal"]}))
        if not report["all_equal"]:
            raise SystemExit(1)
    finally:
        for server in servers:
            server.terminate()
        for server in servers:
            try:
                server.wait(timeout=8)
            except subprocess.TimeoutExpired:
                server.kill()


if __name__ == "__main__":
    main()
