"""Read the public board snapshot once per collection cycle."""
import logging
from datetime import datetime, timedelta, timezone

import requests
from xml.etree import ElementTree

from scrapers.local_scraper import LocalSiteScraper

URL = "https://job-bot-fmiv.vercel.app/api/local_boards"
PREFIXES = {
    "XpressJobs": "https://xpress.jobs/jobs/view/",
    "JobHub.lk": "https://jobhub.lk/en/Sri%20Lanka/job/",
}


def parse_snapshot(payload):
    age = datetime.now(timezone.utc) - datetime.fromisoformat(payload["collected_at"])
    if not -timedelta(minutes=5) <= age <= timedelta(hours=2):
        raise ValueError("Outdated board snapshot")
    result = {}
    for name, prefix in PREFIXES.items():
        rows = payload["boards"].get(name, [])
        result[name] = [row for row in rows if isinstance(row, dict)
                        and row.get("source") == name
                        and all(isinstance(row.get(k), str) and row[k].strip()
                                for k in ("id", "title", "company", "location", "link"))
                        and row["link"].startswith(prefix)]
    return result


def load_boards():
    try:
        response = requests.get(URL, timeout=60, allow_redirects=False)
        response.raise_for_status()
        result = parse_snapshot(response.json())
    except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError) as exc:
        logging.warning("Board snapshot unavailable: %s", exc)
        result = {}
    for source, rows in result.items():
        logging.info("Vercel %s: %d listings", source, len(rows))
    return result


def workflow_boards(sites):
    result = load_boards()
    if not result.get("JobHub.lk"):
        config = next((s for s in sites if s["type"] == "xpressjobs"), {})
        if not config.get("keywords"):
            return result
        try:
            response = requests.get("https://jobhub.lk/job-sitemap.xml", timeout=15)
            response.raise_for_status()
            result["JobHub.lk"] = LocalSiteScraper(config).parse_sitemap(
                response.content, "JobHub.lk", config["keywords"])
            logging.info("JobHub.lk direct sitemap: %d listings", len(result["JobHub.lk"]))
        except (requests.RequestException, ElementTree.ParseError) as exc:
            logging.warning("JobHub.lk direct sitemap failed: %s", exc)
    return result
