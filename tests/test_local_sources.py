import unittest
from unittest.mock import Mock, patch

from scrapers.local_scraper import LocalSiteScraper


class LocalSources(unittest.TestCase):
    def test_sitemap_scope_and_age(self):
        scraper = LocalSiteScraper(dict(name="XpressJobs", url="", keywords=["data analyst"]))
        sitemap = """<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
          <url><loc>https://xpress.jobs/jobs/view/1/data-analyst-bank</loc></url>
          <url><loc>https://xpress.jobs/jobs/view/2/data-analyst</loc><lastmod>2020-01-01</lastmod></url>
          <url><loc>https://xpress.jobs/blog/data-analyst</loc></url>
          <url><loc>https://xpress.jobs/jobs/view/3/accountant</loc></url>
        </urlset>"""
        jobs = scraper._parse_xpressjobs(sitemap)
        self.assertEqual([j["title"] for j in jobs], ["Data Analyst Bank"])

    @patch("scrapers.local_scraper.requests")
    def test_dns_failure_uses_jobhub_once(self, http):
        http.RequestException = OSError
        card = b"""<a class="job-listing" href="/en/Sri%20Lanka/job/Western%20Province/Colombo/1/analyst">
          <h3 class="job-listing-title">Data Analyst</h3>
          <h4 class="job-listing-company">Example</h4>
          <div class="job-listing-footer"><li>Colombo</li><li>Full Time</li><li>Rs 120,000</li></div></a>"""
        http.get.side_effect = [OSError(), Mock(content=card)]
        scraper = LocalSiteScraper(dict(name="iJobs", type="ijobs", url="https://www.ijobs.lk",
                                         additional_queries=["ai"], fallback_url="https://jobhub.lk"))
        jobs = scraper.scrape()
        self.assertEqual(http.get.call_count, 2)
        self.assertEqual(jobs[0]["source"], "JobHub.lk")
        self.assertEqual(jobs[0]["salary"], "Rs 120,000")
        self.assertEqual(jobs[0]["location"], "Colombo, Sri Lanka")

    def test_snapshot_excludes_stale_and_wrong_source(self):
        from datetime import datetime, timezone
        from scrapers.board_snapshot import parse_snapshot
        job = dict(id="1", title="Data Analyst", company="Example", location="Colombo",
                   link="https://xpress.jobs/jobs/view/1/analyst", source="XpressJobs")
        payload = dict(collected_at=datetime.now(timezone.utc).isoformat(),
                       boards={"XpressJobs": [job, dict(job, source="ITPro.lk"),
                                               dict(job, link="https://example.org/")]})
        self.assertEqual(parse_snapshot(payload)["XpressJobs"], [job])
        payload["collected_at"] = "2020-01-01T00:00:00+00:00"
        with self.assertRaises(ValueError):
            parse_snapshot(payload)

    def test_jobhub_sitemap_scope(self):
        scraper = LocalSiteScraper(dict(name="JobHub", url=""))
        xml = """<urlset>
        <url><loc>https://jobhub.lk/en/Sri%20Lanka/job/Western%20Province/Colombo/1/data-analyst-bank</loc></url>
        <url><loc>https://jobhub.lk/en/Maldives/job/2/data-analyst-bank</loc></url>
        </urlset>"""
        rows = scraper.parse_sitemap(xml, "JobHub.lk", ["data analyst"])
        self.assertEqual([j["source"] for j in rows], ["JobHub.lk"])
