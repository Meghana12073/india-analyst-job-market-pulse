"""
Seed the database with a small illustrative snapshot so the dashboard and
SQL queries are runnable immediately after cloning -- before you've plugged
in a real Adzuna key and let the pipeline run for a few weeks.

THIS IS NOT LIVE DATA. It exists purely so `streamlit run dashboard/app.py`
shows something the first time you open this repo. Delete data/job_market.db
and run `python src/fetch_jobs.py` with a real ADZUNA_APP_ID/APP_KEY to
replace it with the real thing -- see README.md.
"""
import random
import sqlite3
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from skills import extract_skills  # noqa: E402

DB_PATH = Path(__file__).parent.parent / "data" / "job_market.db"
SCHEMA_PATH = Path(__file__).parent.parent / "sql" / "schema.sql"

ROLES = ["Data Analyst", "Business Analyst", "Product Analyst"]
CITIES = ["Bangalore", "Mumbai", "Delhi", "Hyderabad", "Pune", "Chennai"]
COMPANIES = [
    "TCS", "Infosys", "Wipro", "Cognizant", "Accenture", "Deloitte", "EXL Service",
    "Fractal Analytics", "Mu Sigma", "LatentView Analytics", "Flipkart", "Swiggy",
    "Zomato", "Axtria", "ZS Associates", "Genpact", "HDFC Bank", "ICICI Bank",
    "Byju's", "Paytm",
]
DESC_TEMPLATES = [
    "Looking for a {role} with strong SQL and Power BI skills. {exp} Advanced Excel required. "
    "Good communication skills and stakeholder management a plus.",
    "{role} role requiring Python (pandas), SQL, and Tableau. {exp} Exposure to statistics and "
    "hypothesis testing preferred.",
    "We need a {role} for our analytics team. Must have Excel, SQL, and basic machine learning "
    "understanding. {exp}",
    "Hiring {role} - skills needed: Power BI, SQL, ETL, and cloud (AWS) exposure. {exp}",
    "{role} opening. 0-1 years experience welcome (fresher-friendly). SQL and Excel mandatory, "
    "Tableau/Power BI a bonus.",
]
EXP_PHRASES = [
    "0-1 years experience.", "1-3 years experience required.", "Fresher welcome, entry-level role.",
    "2+ years preferred but strong freshers considered.", "",
]

random.seed(42)  # reproducible demo data


def make_demo_job(job_idx: int, scraped_date: str) -> dict:
    role = random.choice(ROLES)
    city = random.choice(CITIES)
    company = random.choice(COMPANIES)
    exp = random.choice(EXP_PHRASES)
    description = random.choice(DESC_TEMPLATES).format(role=role, exp=exp)

    base_salary = {"Bangalore": 5.5, "Mumbai": 5.2, "Delhi": 5.0, "Hyderabad": 4.8, "Pune": 4.6, "Chennai": 4.4}[city]
    salary_min = round((base_salary + random.uniform(-1, 0.5)) * 100000, -3)
    salary_max = round(salary_min + random.uniform(50000, 250000), -3)

    return {
        "source": "demo",
        "source_id": f"demo-{job_idx}",
        "search_role": role,
        "search_city": city,
        "title": f"{role} (Fresher){' - Entry Level' if random.random() < 0.3 else ''} - {company}"
                 if random.random() < 0.4 else f"{role} - {company}",
        "company": company,
        "location_display": f"{city}, India",
        "salary_min": salary_min,
        "salary_max": salary_max,
        "salary_is_predicted": random.choice([0, 1]),
        "contract_type": random.choice(["permanent", "permanent", "permanent", None]),
        "description": description,
        "posting_created_at": scraped_date,
        "scraped_date": scraped_date,
        "redirect_url": None,
    }


def seed(n_weeks: int = 6, jobs_per_week: int = 90) -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA_PATH.read_text())

    job_idx = 0
    today = date.today()
    for week in range(n_weeks, 0, -1):
        scraped_date = (today - timedelta(weeks=week)).isoformat()
        for _ in range(jobs_per_week):
            job_idx += 1
            job = make_demo_job(job_idx, scraped_date)
            cur = conn.execute(
                """
                INSERT OR IGNORE INTO job_postings (
                    source, source_id, search_role, search_city, title, company,
                    location_display, salary_min, salary_max, salary_is_predicted,
                    contract_type, description, posting_created_at, scraped_date, redirect_url
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                tuple(job.values()),
            )
            if cur.rowcount:
                job_posting_id = cur.lastrowid
                for skill in extract_skills(f"{job['title']} {job['description']}"):
                    conn.execute(
                        "INSERT OR IGNORE INTO job_skills (job_posting_id, skill) VALUES (?, ?)",
                        (job_posting_id, skill),
                    )
    conn.commit()
    count = conn.execute("SELECT COUNT(*) FROM job_postings").fetchone()[0]
    conn.close()
    print(f"Seeded demo database with {count} illustrative postings across {n_weeks} weekly snapshots -> {DB_PATH}")


if __name__ == "__main__":
    seed()
