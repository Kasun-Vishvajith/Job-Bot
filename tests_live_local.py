"""Read-only live check for the two local collection paths."""
import logging
from collections import Counter

import yaml

from scrapers.local_scraper import LocalSiteScraper


def main():
    logging.basicConfig(level=logging.INFO)
    with open("config.yaml", encoding="utf8") as stream:
        sites = yaml.safe_load(stream)["job_sites"]["local_sites"]["sites"]
    missing = {"xpressjobs", "ijobs"}
    for site in sites:
        if site["type"] not in missing or not site.get("enabled", True):
            continue
        jobs = LocalSiteScraper(site).scrape()
        print(site["name"], "actual sources:", dict(Counter(job["source"] for job in jobs)))
        if jobs and all(job["title"] and job["link"].startswith("https://") for job in jobs):
            missing.remove(site["type"])
    if missing:
        raise SystemExit(f"No usable listings for {sorted(missing)}")


if __name__ == "__main__":
    main()
