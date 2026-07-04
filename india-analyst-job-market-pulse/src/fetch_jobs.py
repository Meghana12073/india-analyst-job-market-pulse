"""
Weekly ingestion job: pull live Data/Business/Product Analyst postings
across major Indian cities from the Adzuna Job Search API and append
them as a dated snapshot into SQLite.

WHY ADZUNA AND NOT SCRAPING NAUKRI/LINKEDIN DIRECTLY:
Naukri and LinkedIn sit behind bot-detection (Akamai/PerimeterX) and
scraping them breaks their Terms of Service -- a real risk for something
that's going to sit on your public GitHub with your name on it. Adzuna is
a legitimate job-aggregator with a free, documented, ToS-compliant API
that already indexes postings originally listed on Naukri, Indeed,
company career pages, etc. for the Indian market (country code "in").
Same end result -- a live job-market dataset -- built on a foundation that
won't get your IP banned or your repo taken down.

Get a free key in ~2 minutes: https://developer.adzuna.com/signup
Then set ADZUNA_APP_ID / ADZUNA_APP_KEY as environment variables
(locally via .env, or as GitHub Secrets for the Actions workflow).
"""
import os
import sqlite3
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).parent))
from skills import extract_skills, looks_entry_level  # noqa: E402

DB_PATH = Path(__file__).parent.parent / "data" / "job_market.db"
SCHEMA_PATH = Path(__file__).parent.parent / "sql" / "schema.sql"

ROLES = ["Data Analyst", "Business Analyst", "Product Analyst"]
CITIES = ["Bangalore", "Mumbai", "Delhi", "Hyderabad", "Pune", "Chennai"]
RESULTS_PER_PAGE = 50
MAX_PAGES_PER_QUERY = 2  # 2 x 50 = up to 100 postings per (role, city) per run
COUNTRY = "in"
BASE_URL = f"https://api.adzuna.com/v1/api/jobs/{COUNTRY}/search"


def get_credentials() -> tuple[str, str]:
    app_id = os.environ.get("ADZUNA_APP_ID")
    app_key = os.environ.get("ADZUNA_APP_KEY")
    if not app_id or not app_key:
        raise RuntimeError(
            "Missing ADZUNA_APP_ID / ADZUNA_APP_KEY environment variables. "
            "Sign up free at https://developer.adzuna.com/signup, then set them "
            "locally (.env) or as GitHub Secrets for the Actions workflow."
        )
    return app_id, app_key


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA_PATH.read_text())
    conn.commit()


def fetch_page(role: str, city: str, page: int, app_id: str, app_key: str) -> dict:
    resp = requests.get(
        f"{BASE_URL}/{page}",
        params={
            "app_id": app_id,
            "app_key": app_key,
            "what": role,
            "where": city,
            "results_per_page": RESULTS_PER_PAGE,
            "content-type": "application/json",
        },
        timeout=20,
    )
    resp.raise_for_status()
    return resp.json()


def upsert_posting(conn: sqlite3.Connection, role: str, city: str, job: dict, scraped_date: str) -> None:
    description = job.get("description", "") or ""
    title = job.get("title", "") or ""

    cur = conn.execute(
        """
        INSERT OR IGNORE INTO job_postings (
            source, source_id, search_role, search_city, title, company,
            location_display, salary_min, salary_max, salary_is_predicted,
            contract_type, description, posting_created_at, scraped_date, redirect_url
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "adzuna",
            str(job.get("id")),
            role,
            city,
            title,
            (job.get("company") or {}).get("display_name"),
            (job.get("location") or {}).get("display_name"),
            job.get("salary_min"),
            job.get("salary_max"),
            int(bool(job.get("salary_is_predicted"))),
            job.get("contract_type"),
            description,
            job.get("created"),
            scraped_date,
            job.get("redirect_url"),
        ),
    )
    if cur.rowcount == 0:
        return  # already have this (source_id, scraped_date) pair

    job_posting_id = cur.lastrowid
    for skill in extract_skills(f"{title} {description}"):
        conn.execute(
            "INSERT OR IGNORE INTO job_skills (job_posting_id, skill) VALUES (?, ?)",
            (job_posting_id, skill),
        )


def run(dry_run: bool = False) -> int:
    app_id, app_key = get_credentials()
    scraped_date = date.today().isoformat()

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    init_db(conn)

    total_new = 0
    for role in ROLES:
        for city in CITIES:
            for page in range(1, MAX_PAGES_PER_QUERY + 1):
                try:
                    payload = fetch_page(role, city, page, app_id, app_key)
                except requests.HTTPError as e:
                    print(f"  [warn] {role} / {city} page {page}: HTTP {e.response.status_code}")
                    break

                results = payload.get("results", [])
                if not results:
                    break

                before = conn.total_changes
                for job in results:
                    upsert_posting(conn, role, city, job, scraped_date)
                inserted = conn.total_changes - before
                total_new += inserted
                print(f"  {role:<16} | {city:<10} | page {page} | {len(results):>3} fetched | {inserted:>3} new rows")

                time.sleep(0.5)  # be a polite API citizen

    conn.commit()
    conn.close()
    print(f"\nDone. {total_new} new (posting, snapshot-date) rows written for {scraped_date}.")
    return total_new


if __name__ == "__main__":
    run()
