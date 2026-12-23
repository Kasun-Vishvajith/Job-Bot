import sys
import types
import unittest
from urllib.parse import quote


if "requests" not in sys.modules:
    sys.modules["requests"] = types.SimpleNamespace(
        utils=types.SimpleNamespace(quote=quote),
        get=None,
    )

if "bs4" not in sys.modules:
    class _Text:
        def __init__(self, value, *_args, **_kwargs):
            self.value = value or ""

        def get_text(self, *_args, **_kwargs):
            return self.value

    module = types.ModuleType("bs4")
    module.BeautifulSoup = _Text
    sys.modules["bs4"] = module

from scrapers.remote_scraper import RemoteJobBoardScraper


class AshbyScraperTests(unittest.TestCase):
    def test_reads_structured_job_and_salary(self):
        scraper = RemoteJobBoardScraper({
            "match_keywords": ["data engineer"],
            "max_results_per_source": 20,
        })
        scraper._get_json = lambda _url: {"jobs": [{
            "title": "Junior Data Engineer",
            "location": "Remote - Worldwide",
            "descriptionPlain": "Entry-level data engineer role",
            "jobUrl": "https://jobs.ashbyhq.com/example/123",
            "publishedAt": "2026-09-10T00:00:00Z",
            "employmentType": "FullTime",
            "isRemote": True,
            "compensation": {
                "scrapeableCompensationSalarySummary": "USD 60,000 - 75,000"
            },
        }]}

        jobs = scraper._scrape_ashby({
            "name": "Ashby",
            "companies": ["example-company"],
        })

        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["company"], "Example Company")
        self.assertEqual(jobs[0]["salary"], "USD 60,000 - 75,000")
        self.assertEqual(jobs[0]["work_type"], "Remote")

    def test_ignores_unrelated_roles(self):
        scraper = RemoteJobBoardScraper({"match_keywords": ["data engineer"]})
        scraper._get_json = lambda _url: {"jobs": [{
            "title": "Account Executive",
            "location": "Remote",
            "descriptionPlain": "Sales role",
            "jobUrl": "https://jobs.ashbyhq.com/example/456",
        }]}

        jobs = scraper._scrape_ashby({"name": "Ashby", "companies": ["example"]})
        self.assertEqual(jobs, [])


class ExpandedSourcesTests(unittest.TestCase):
    def test_country_and_detail(self):
        scraper = RemoteJobBoardScraper({"match_keywords": ["data analyst"]})
        row = {"id": "123", "name": "Data Analyst", "company": {"name": "Example"},
               "location": {"country": "lk", "hybrid": True}}
        def fetch(url):
            if url.endswith("/123"):
                return {"jobAd": {"sections": {"jobDescription": {
                    "text": "Salary: Rs. 120,000 - 180,000 per month"}}}}
            self.assertIn("country=lk", url)
            return {"content": [row, dict(row, location={"country": "gb"})]}
        scraper._get_json = fetch
        jobs = scraper._smartrecruiters({"name": "SR", "companies": ["example"]})
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["work_type"], "Hybrid")
        self.assertEqual(jobs[0]["salary"], "Rs. 120,000 - 180,000 per month")

    def test_workable_scope(self):
        scraper = RemoteJobBoardScraper({})
        row = {"title": "Data Engineer", "url": "https://example.org", "country": "France"}
        scraper._get_json = lambda _: {"jobs": [row, dict(row, country="Sri Lanka"),
                                                dict(row, telecommuting=True)]}
        jobs = scraper._workable({"name": "Workable", "companies": ["example"]})
        self.assertEqual([j["work_type"] for j in jobs], ["On-site", "Remote"])

    def test_nomads_salary_context(self):
        scraper = RemoteJobBoardScraper({})
        scraper._get_json = lambda _: [{"title": "Data Analyst", "url": "https://example.org",
                                       "description": "Training budget $200/month. Salary USD 50k-65k/year"}]
        job = scraper._working_nomads({"name": "Nomads"})[0]
        self.assertEqual(job["salary"], "USD 50k-65k/year")


if __name__ == "__main__":
    unittest.main()
