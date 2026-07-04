# India Analyst Job Market Pulse

**A self-updating pipeline that tracks live Data/Business/Product Analyst job postings across 6 Indian cities — so I could analyze the exact market I was applying to, instead of another Kaggle CSV.**

Every week, this repo pulls fresh postings, extracts the skills each one asks for, and rebuilds a dashboard showing what's actually in demand right now — not what a 2019 dataset says was in demand.

![Dashboard preview](outputs/dashboard_preview.png)

## Why this is a live pipeline, not a one-off notebook

Most fresher analytics projects run once against a static CSV. This one:
- Pulls from a **live jobs API** every week via a **GitHub Actions cron job** (`.github/workflows/weekly_pull.yml`) — zero manual re-running
- Stores every pull as a **dated snapshot** in SQLite, so "week-over-week net new postings by company" is a real, queryable metric, not a one-time count
- Ships with SQL you can actually read (`sql/analysis_queries.sql`) and a hand-written skill-extraction module (`src/skills.py`) instead of an opaque NLP model

## A senior-analyst decision worth explaining if asked

The original plan for this project was to scrape Naukri/LinkedIn directly. I didn't, on purpose:

- Naukri and LinkedIn sit behind bot-detection (Akamai/PerimeterX), so a scraper breaks constantly and is fighting an adversarial system
- Scraping LinkedIn specifically violates its Terms of Service — a real risk to have permanently attached to your name on a public GitHub repo
- **[Adzuna](https://developer.adzuna.com/)** is a legitimate, free, documented job-aggregator API that already indexes postings originally listed on Naukri, Indeed, and company career pages for the Indian market — same end result (a live job-market dataset), zero ToS risk, and an API contract that won't silently break when a website redesigns its HTML

This is the kind of build-vs-buy tradeoff a senior analyst makes before writing a line of scraper code, and it's a better interview answer than "I scraped Naukri."

## What it actually measures
- **Top requested skills**, overall and by city, extracted from real posting text (not a taxonomy someone else built)
- **Median salary band by city**, using only employer-stated figures (Adzuna also returns algorithmic salary estimates — this project explicitly excludes those to avoid contaminating the "real" number with a black box)
- **Week-over-week net new postings by company** — who's actually accelerating hiring right now, not just who has the most listings sitting stale online
- **The "entry-level" honesty check** — of postings whose *title* says fresher/entry-level, how many actually require 0 years experience in the fine print vs. quietly asking for 1–3 years

## ⚠️ Read this before you present this project to a recruiter

This repo ships with `data/job_market.db` pre-populated by `src/seed_demo_data.py` — **illustrative demo postings**, not real live data, so the dashboard works the moment you clone the repo. The dashboard itself displays a visible warning banner whenever it's showing demo data, so you can't accidentally present it as real.

**To make it real (takes ~5 minutes):**
1. Get a free key at [developer.adzuna.com/signup](https://developer.adzuna.com/signup)
2. Add `ADZUNA_APP_ID` and `ADZUNA_APP_KEY` as repo secrets (Settings → Secrets and variables → Actions) — or in a local `.env` copied from `.env.example`
3. Delete `data/job_market.db`, run `python src/fetch_jobs.py` once locally to seed it with real postings, commit it
4. Push. The GitHub Actions workflow takes over from there, running every Monday automatically

Once it's run for 2+ weeks on real data, the "net new postings" and "week-over-week trend" numbers in your resume bullets are real numbers you ran yourself — not placeholders. Don't put specific percentages on your resume until you've actually let this run against live data.

## Repo structure
```
├── .github/workflows/weekly_pull.yml   # cron job: runs fetch_jobs.py every Monday, commits the DB
├── data/job_market.db                  # SQLite — starts as demo data, becomes real after step above
├── dashboard/app.py                    # Streamlit dashboard
├── sql/
│   ├── schema.sql                      # append-only snapshot log design
│   └── analysis_queries.sql            # 7 annotated queries — skills, salary, net-new, honesty check
├── src/
│   ├── fetch_jobs.py                   # live ingestion from the Adzuna API
│   ├── seed_demo_data.py               # illustrative demo data generator
│   └── skills.py                       # transparent keyword-based skill extraction
├── requirements.txt
└── .env.example
```

## Run it locally
```bash
pip install -r requirements.txt

# Option A: demo data (works immediately, no API key needed)
python src/seed_demo_data.py

# Option B: real live data (needs a free Adzuna key, see above)
cp .env.example .env   # then fill in your key
python src/fetch_jobs.py

# Either way, view the dashboard:
streamlit run dashboard/app.py
```

## Design notes worth knowing if asked in an interview
- **Why SQLite and not Postgres:** this is a single-writer weekly batch job with a dataset that will stay in the low tens of thousands of rows for years — SQLite is the honest choice, not a compromise. It also means anyone can clone the repo and query the database with zero setup, which matters for a portfolio piece people are actually going to open.
- **Why append-only snapshots instead of upserting to "latest state":** the whole value of this dataset is *change over time* — net-new postings, weeks-live per posting, skill-demand trend. An upsert-only table would make every one of those questions unanswerable a month from now.
- **Why keyword extraction instead of an NLP/embedding model for skills:** for a fixed, known vocabulary (SQL, Power BI, Python, etc.) a transparent regex list is more precise, faster, and — critically — auditable. You can point at `SKILL_PATTERNS` in an interview and explain exactly why a posting got tagged, which a fine-tuned classifier doesn't let you do as easily.
- **Known limitation:** Adzuna aggregates postings from many boards but doesn't have 1:1 coverage of every Naukri/LinkedIn listing, so absolute volume numbers will run lower than what you'd see manually browsing Naukri. The *relative* signal (skill mix, week-over-week trend, city comparison) is the trustworthy part of this dataset, not the absolute count — worth saying explicitly rather than overselling it.
