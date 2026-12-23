"""Fixed public-board snapshot. No user data, credentials or caller-supplied URLs."""
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler
from pathlib import Path

import yaml
import requests
from xml.etree import ElementTree

from scrapers.local_scraper import LocalSiteScraper


def jobhub_listings(scraper, keywords, status):
    rows = scraper.jobhub()
    if rows:
        return rows
    try:
        response = requests.get("https://jobhub.lk/job-sitemap.xml", timeout=8)
        status["sitemap_http"] = response.status_code
        status["sitemap_bytes"] = len(response.content)
        response.raise_for_status()
        return scraper.parse_sitemap(response.content, "JobHub.lk", keywords)
    except (requests.RequestException, ElementTree.ParseError) as exc:
        status["error"] = type(exc).__name__
        return []


def snapshot():
    config = Path(__file__).resolve().parents[1] / "config.yaml"
    sites = yaml.safe_load(config.read_text(encoding="utf8"))["job_sites"]["local_sites"]["sites"]
    boards = {s["type"]: LocalSiteScraper(s) for s in sites if s.get("enabled", True)}
    status = {}
    with ThreadPoolExecutor(max_workers=2) as pool:
        tasks = {
            "XpressJobs": pool.submit(boards["xpressjobs"]._primary),
            "JobHub.lk": pool.submit(jobhub_listings, boards["ijobs"], boards["xpressjobs"].config["keywords"], status),
        }
        results = {name: task.result() for name, task in tasks.items()}
    return {"collected_at": datetime.now(timezone.utc).isoformat(), "boards": results, "jobhub": status}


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
