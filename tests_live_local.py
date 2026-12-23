"""Read-only live check for the two local collection paths."""
import logging
from collections import Counter

import yaml

from scrapers.local_scraper import LocalSiteScraper


def main():
    logging.basicConfig(level=logging.INFO)
    with open("config.yaml", encoding="utf8") as stream:
        sites = yaml.safe_load(stream)["job_sites"]["local_sites"]["sites"]
    expected = {"xpressjobs": ("XpressJobs", "https://xpress.jobs/jobs/view/"),
                "ijobs": ("JobHub.lk", "https://jobhub.lk/en/Sri%20Lanka/job/")}
    missing = set(expected)
    for site in sites:
        if site["type"] not in missing or not site.get("enabled", True):
            continue
        scraper = LocalSiteScraper(site)
        jobs = scraper.jobhub() if site["type"] == "ijobs" else scraper.scrape()
        print(site["name"], "actual sources:", dict(Counter(job["source"] for job in jobs)))
        source, prefix = expected[site["type"]]
        if jobs and all(job["source"] == source and job["title"] and job["link"].startswith(prefix) for job in jobs):
            print("Sample:", jobs[0]["link"])
            missing.remove(site["type"])
    if missing:
        raise SystemExit(f"No usable listings for {sorted(missing)}")


if __name__ == "__main__":
    main()
