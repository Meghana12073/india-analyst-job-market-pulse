"""
Keyword-based skill extraction from job description text.

Deliberately simple (regex word-boundary matching, not an NLP model) because
for structured skill tags in job postings, precision matters more than
recall, and a transparent keyword list is auditable -- you can look at
SKILL_PATTERNS and know exactly why a job got tagged "SQL". A resume line
that says "NLP keyword parsing" should be backed by code you can actually
explain in an interview, not a black-box classifier.
"""
import re

# Canonical skill -> regex alternatives that should match it.
# Ordered roughly by how often each appears in Indian analyst postings.
SKILL_PATTERNS: dict[str, str] = {
    "SQL":            r"\bSQL\b|\bMySQL\b|\bPostgreSQL\b|\bT-SQL\b|\bPL/SQL\b",
    "Excel":          r"\bExcel\b|\bMS Excel\b|\bVLOOKUP\b|\bpivot table",
    "Power BI":       r"\bPower ?BI\b",
    "Tableau":        r"\bTableau\b",
    "Python":         r"\bPython\b|\bpandas\b|\bnumpy\b",
    "R":              r"(?<![A-Za-z])R(?![A-Za-z])(?=\s*(programming|language|studio|stats|statistical))",
    "Statistics":     r"\bstatistic(s|al)\b|\bhypothesis testing\b|\bregression\b",
    "Machine Learning": r"\bmachine learning\b|\bML\b(?!\w)",
    "Advanced Excel": r"\badvanced excel\b|\bmacros\b|\bVBA\b",
    "Looker/GA":      r"\bLooker\b|\bGoogle Analytics\b|\bGA4\b",
    "AWS/Cloud":      r"\bAWS\b|\bAzure\b|\bGCP\b|\bcloud\b",
    "Communication":  r"\bcommunication skills\b|\bstakeholder management\b|\bpresentation skills\b",
    "ETL":            r"\bETL\b|\bdata pipeline",
    "Spark/Big Data": r"\bSpark\b|\bHadoop\b|\bbig data\b",
}

FRESHER_PATTERNS = re.compile(
    r"\b0\s*-\s*1\s*years?\b|\bfresher\b|\bentry[\s-]level\b|\b0\s*to\s*1\s*year\b|\bno experience\b",
    re.IGNORECASE,
)


def extract_skills(description: str) -> list[str]:
    """Return the sorted list of canonical skills found in a job description."""
    if not description:
        return []
    found = []
    for skill, pattern in SKILL_PATTERNS.items():
        if re.search(pattern, description, re.IGNORECASE):
            found.append(skill)
    return sorted(found)


def looks_entry_level(description: str, title: str = "") -> bool:
    text = f"{title} {description}"
    return bool(FRESHER_PATTERNS.search(text))


if __name__ == "__main__":
    sample = (
        "We need a Data Analyst with strong SQL and Power BI skills. "
        "Advanced Excel and basic Python (pandas) preferred. Fresher-friendly, 0-1 years experience."
    )
    print("Skills:", extract_skills(sample))
    print("Entry level:", looks_entry_level(sample))
