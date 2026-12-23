# Job Alert Bot

Automatically searches for technical early-career jobs and sends email plus Telegram alerts for new matches. The default configuration is tuned for worldwide remote, permanent roles requiring 0-3 years of experience, with an emphasis on AI/ML, automation, data, DevOps/cloud/platform, and automotive software/data engineering.

The collector runs twice daily on GitHub Actions. The private dashboard is designed for Vercel and reads its data through a server-side API backed by PostgreSQL.

Jobs and the skill roadmap are integrated into `index.html` as one single-page interface; switching views never reloads or navigates away from the dashboard.

## What It Searches

- SmartRecruiters queries Sri Lanka directly for IFS and Avery Dennison. JobPal.lk uses its vacancy RSS feed and structured job details. ITPro.lk covers seven categories.
- Working Nomads and Jobspresso provide global feeds. Workable checks configured employers for remote and Sri Lankan listings. Remote listings can have geographic restrictions.
- These additions need no API keys. Edit `job_sites.remote_job_boards.sources` in `config.yaml` to change feeds and employer identifiers. Source counts precede profile filtering and deduplication.
- Salary extraction uses published fields and pay text, including LKR and Rs. ranges. Missing amounts stay unknown. Review the linked posting for eligibility and pay terms.

- Broad remote feeds: Remotive, Arbeitnow, RemoteOK, Jobicy, Himalayas, and We Work Remotely RSS
- XpressJobs uses the public sitemap. Titles include the employer slug, and the sitemap does not provide separate company, salary or posting date fields. Entries last modified over 30 days ago are skipped.
- iJobs.lk is retried each run. If unavailable or empty, the collector checks up to three pages of JobHub.lk IT vacancies under their own source name. TopJobs remains enabled.
- Scheduled Actions runs set `USE_BOARD_SNAPSHOT=1` and read a cached Vercel function at `/api/local_boards` once per cycle. It only returns public vacancy metadata. No database, personal scores or notifications are involved. The client in `scrapers/board_snapshot.py` rejects snapshots older than two hours and checks source URLs. Update its URL if moving the production Vercel project.
- XpressJobs was verified from Actions through Vercel. JobHub returned HTTP 403 from both hosts during testing. Its public Sri Lankan vacancy sitemap worked locally. The workflow retries each run. If a source is empty, the collector still tries direct collection and regional ITPro.lk feeds. Regional results are labeled separately.
- To verify both actual sources without sending alerts or updating the database, select the local source check when manually dispatching Job Alert Bot. The check fails if either board has no verified listings. Scheduled runs continue with available listings even when one board is unavailable.
- Public ATS feeds: selected Greenhouse, Lever, and Ashby employers, including AI, data, remote-first, mobility, and automotive companies
- Direct employer pages: WSO2, IFS, Sysco LABS, 99x, Rootcode, LSEG, and Virtusa
- Secondary discovery pages include Wellfound, YC Jobs, Working Nomads, Real Work From Anywhere, Remote.com, DataScienceJobs, AIJobs, Jobspresso, Arc, Turing, and Toptal

LinkedIn public search is enabled on a best-effort basis for both Sri Lanka-eligible remote roles and Sri Lankan roles of all work types. Indeed and Glassdoor remain disabled because hosted runners are commonly blocked.

## Current Target Profile

The included `config.yaml` is focused on:

- International remote jobs that explicitly include worldwide, Sri Lanka, Asia, or APAC eligibility
- Remote, hybrid, and on-site jobs throughout Sri Lanka
- Data science, data analyst, machine learning, AI, analytics, BI, Python data, and related roles
- Permanent graduate, new-grad, junior, associate, entry-level, early-career, or explicit 0-3 year roles
- A final-year data science profile with three months of software engineering and data science internship experience
- Filtering out senior, lead, staff, principal, head, director, VP, and roles asking for high experience

Hybrid and on-site jobs are accepted only when they match the configured Sri Lanka location rules.

## Setup

1. Fork or clone the repo.

```bash
git clone https://github.com/YOUR_USERNAME/job-alert-bot.git
cd job-alert-bot
```

2. Install dependencies locally if you want to test it.

```bash
pip install -r requirements.txt
python collector.py
```

3. Edit `config.yaml`.

Important sections:

- `profile.keywords`: data skills and target roles
- `profile.must_have_keywords`: junior, graduate, entry-level, and 0-3 year indicators
- `profile.work_types`: controls `remote`, `hybrid`, and `on-site` acceptance
- `job_sites.remote_job_boards.search_terms`: the main worldwide remote search queries
- `job_sites.linkedin.search_queries` and `job_sites.indeed.search_queries`: remote plus Colombo/Sri Lanka queries
- `filtering.enforce_entry_level` and `max_years_experience`: keep matching within 0-3 years
- `filtering.permanent_only`: rejects internships, temporary, seasonal, and contract roles when those types are explicit
- `ai_filtering.min_suitability_score`: raise or lower how selective Gemini should be

## GitHub Secrets

Add these in your GitHub repository under Settings -> Secrets and variables -> Actions:

| Secret Name | Purpose |
|---|---|
| `GMAIL_SENDER` | Gmail account used to send alerts |
| `GMAIL_RECIPIENT` | Email address that receives alerts |
| `GMAIL_APP_PASSWORD` | Gmail app password, not your normal Gmail password |
| `TELEGRAM_BOT_TOKEN` | Telegram bot token |
| `TELEGRAM_CHAT_ID` | Telegram chat ID |
| `GEMINI_API_KEY` | Optional but recommended Gemini API key |
| `DATABASE_URL` | Private PostgreSQL connection string shared with Vercel |

If `GEMINI_API_KEY` is missing, the bot still runs and uses the normal keyword filter only.

## GitHub Actions

The workflow runs at 12:00 AM and 12:00 PM Sri Lanka time with a 45-minute safety timeout. API and RSS feeds are fetched once per run; HTML discovery pages are also fetched only once each.

You can also run it manually from the Actions tab with `Run workflow`.

After each successful run, the workflow saves job state to the private PostgreSQL database. Collected jobs are never committed to this public repository.

## Private Vercel deployment

1. Import this GitHub repository into Vercel.
2. In the Vercel project, open **Storage**, create a free Neon Postgres database, and connect it to the project. The app accepts either `DATABASE_URL` or Neon's project-prefixed `JOB_BOT_POSTGRES_URL` variable.
3. Under **Settings → Deployment Protection**, enable **Vercel Authentication** for production and preview deployments. Without this step, the dashboard is public.
4. Do not add Gemini, Gmail, or Telegram credentials to Vercel; the dashboard does not use them. They belong only in GitHub Actions secrets.
5. Deploy the project. The `/api/jobs` function creates the small state table automatically on first use.
6. Copy the same `DATABASE_URL` value into the GitHub repository secret named `DATABASE_URL`. Add `GEMINI_API_KEY` to GitHub Actions secrets as well.
7. Re-enable the **Job Alert Bot** workflow in GitHub Actions and run it manually once. The first run starts with an empty private database.

The dashboard shows salary exactly when the source listing or Gemini finds explicit numeric compensation. It displays **Not mentioned** when the listing provides none; Gemini is instructed never to estimate it.

## Project Structure

```text
job-alert-bot/
├── collector.py
├── config.yaml
├── requirements.txt
├── .github/workflows/job_alert.yml
├── scrapers/
│   ├── remote_scraper.py
│   ├── linkedin_scraper.py
│   ├── indeed_scraper.py
│   ├── local_scraper.py
│   └── company_scraper.py
├── utils/
│   ├── filter.py
│   ├── ai_filter.py
│   ├── database.py
│   └── notifier.py
├── api/jobs.py
└── vercel.json
```

## How Filtering Works

1. Scrapers collect raw jobs from all enabled sources.
2. `utils/filter.py` keeps jobs that match data-related keywords.
3. If `filtering.enforce_entry_level` is true, the job must mention an early-career signal or an explicit experience requirement no higher than the configured three years.
4. International remote roles must explicitly include worldwide, Sri Lanka, Asia, or APAC eligibility. Sri Lankan remote, hybrid, and on-site roles are accepted.
5. `utils/database.py` applies a deterministic, non-AI duplicate gate before Gemini. It matches exact IDs, normalized listing URLs, and normalized company-plus-position identities, including duplicates returned by different sources in the same run.
6. An existing vacancy is reconsidered only when its position, application deadline, salary, or location gains or changes information. The new record is marked as an updated listing and linked to the record it supersedes.
7. `utils/ai_filter.py` optionally asks Gemini to score only the remaining new or updated jobs and reject weak matches, senior roles, hybrid/on-site roles outside Sri Lanka, or region-restricted remote roles.
8. `utils/notifier.py` sends alerts and labels changed listings in the dashboard, email, and Telegram output.

## Adding More Remote Searches

Add terms under `job_sites.remote_job_boards.search_terms`:

```yaml
job_sites:
  remote_job_boards:
    search_terms:
      - "AI engineer"
      - "junior data engineer"
      - "entry level machine learning engineer"
      - "graduate DevOps engineer"
```

The API-first sources use `match_keywords` for broad local filtering; `search_terms` are retained for optional HTML scrapers.

## Adding Company Pages

Add pages under `job_sites.company_pages.pages`:

```yaml
- name: "Example Company"
  url: "https://example.com/careers"
  type: "generic"
  keywords: ["data", "analytics", "machine learning", "AI", "DevOps", "junior"]
```

Generic career-page scraping is best-effort. Some company sites render jobs with JavaScript or block automated requests, so dedicated remote job boards usually give better results.

## Troubleshooting

No alerts:

- Check the latest GitHub Actions log.
- Confirm at least one source returned jobs.
- Make sure Gmail and Telegram secrets are set correctly.
- Lower `ai_filtering.min_suitability_score` if Gemini is rejecting too much.

Too many irrelevant alerts:

- Remove `hybrid` and `on-site` from `profile.work_types` if you want worldwide remote-only results.
- Keep `filtering.enforce_entry_level: true`.
- Add senior terms to `profile.exclude_keywords`.
- Raise `ai_filtering.min_suitability_score`.

Scraper returns 0 jobs:

- LinkedIn and Indeed may block GitHub Actions traffic.
- Remote-board APIs can change or temporarily rate-limit requests.
- One failing source does not stop the bot; it logs the error and continues with the others.

## Notes

- The default search is intentionally broad across remote boards to maximize discovery.
- The early-career filter is intentionally strict: permanent 0-3 year roles are prioritized and internships are rejected.
- PostgreSQL is the private duplicate and listing-version database used by both GitHub Actions and Vercel.
- Local runs without `DATABASE_URL` still use ignored `data/seen_jobs.json` and `data/seen_jobs.js` files for development only.
