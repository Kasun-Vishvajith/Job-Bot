"""Require actual listings from each remote board before counting the check as passed."""
import logging

import yaml
from scrapers.board_snapshot import workflow_boards, PREFIXES


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with open("config.yaml", encoding="utf8") as config:
        boards = workflow_boards(yaml.safe_load(config)["job_sites"]["local_sites"]["sites"])
    for name, rows in boards.items():
        if rows:
            print(name, "Sample:", rows[0]["link"])
    missing = [name for name in PREFIXES if not boards.get(name)]
    if missing:
        raise SystemExit(f"No verified cloud listings for {missing}")
