"""Fixed public-board snapshot. No user data, credentials or caller-supplied URLs."""
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler
from pathlib import Path

import yaml

from scrapers.local_scraper import LocalSiteScraper


def snapshot():
    config = Path(__file__).resolve().parents[1] / "config.yaml"
    sites = yaml.safe_load(config.read_text(encoding="utf8"))["job_sites"]["local_sites"]["sites"]
    boards = {s["type"]: LocalSiteScraper(s) for s in sites if s.get("enabled", True)}
    with ThreadPoolExecutor(max_workers=2) as pool:
        tasks = {
            "XpressJobs": pool.submit(boards["xpressjobs"]._primary),
            "JobHub.lk": pool.submit(boards["ijobs"].jobhub),
        }
        results = {name: task.result() for name, task in tasks.items()}
    return {"collected_at": datetime.now(timezone.utc).isoformat(), "boards": results}


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if "?" in self.path:
            self.send_error(400)
            return
        payload = snapshot()
        data = json.dumps(payload).encode()
        complete = all(payload["boards"].values())
        self.send_response(200 if any(payload["boards"].values()) else 503)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "public, max-age=0, must-revalidate")
        self.send_header("Vercel-CDN-Cache-Control", "s-maxage=3600" if complete else "s-maxage=300")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
