-- ============================================================
-- India Data/Business/Product Analyst Job Market Pulse
-- Analysis queries -- run against data/job_market.db
-- ============================================================

-- 1. Top requested skills overall, this week's snapshot
-- (uses the LATEST scraped_date so a job re-appearing every week doesn't
--  get its skills double-counted across snapshots)
WITH latest AS (SELECT MAX(scraped_date) AS d FROM job_postings)
SELECT
    s.skill,
    COUNT(DISTINCT jp.id)                                   AS postings_mentioning,
    ROUND(100.0 * COUNT(DISTINCT jp.id) /
        (SELECT COUNT(*) FROM job_postings WHERE scraped_date = (SELECT d FROM latest)), 1) AS pct_of_postings
FROM job_postings jp
JOIN job_skills s ON s.job_posting_id = jp.id
WHERE jp.scraped_date = (SELECT d FROM latest)
GROUP BY s.skill
ORDER BY postings_mentioning DESC;


-- 2. Skill demand by city (this week) -- which cities actually want Python vs. just Excel
WITH latest AS (SELECT MAX(scraped_date) AS d FROM job_postings)
SELECT
    jp.search_city,
    s.skill,
    COUNT(DISTINCT jp.id) AS postings
FROM job_postings jp
JOIN job_skills s ON s.job_posting_id = jp.id
WHERE jp.scraped_date = (SELECT d FROM latest)
GROUP BY jp.search_city, s.skill
ORDER BY jp.search_city, postings DESC;


-- 3. Median salary band by city (employer-stated only, salary_is_predicted = 0)
--    SQLite has no MEDIAN(), so this uses the standard percentile-via-row-number trick.
WITH latest AS (SELECT MAX(scraped_date) AS d FROM job_postings),
     stated AS (
        SELECT search_city, (salary_min + salary_max) / 2.0 AS mid_salary
        FROM job_postings
        WHERE scraped_date = (SELECT d FROM latest)
          AND salary_is_predicted = 0
          AND salary_min IS NOT NULL AND salary_max IS NOT NULL
     ),
     ranked AS (
        SELECT search_city, mid_salary,
               ROW_NUMBER() OVER (PARTITION BY search_city ORDER BY mid_salary) AS rn,
               COUNT(*) OVER (PARTITION BY search_city) AS cnt
        FROM stated
     )
SELECT search_city, ROUND(AVG(mid_salary), 0) AS median_salary_rs
FROM ranked
WHERE rn IN ((cnt + 1) / 2, (cnt + 2) / 2)
GROUP BY search_city
ORDER BY median_salary_rs DESC;


-- 4. Week-over-week NET NEW postings by company
--    "Net new" = source_id seen this week that was NOT seen last week.
--    This is the number that actually signals "who's hiring fastest right now",
--    not just "who has the most postings" (which rewards companies that never
--    take listings down).
WITH weeks AS (
    SELECT DISTINCT scraped_date FROM job_postings ORDER BY scraped_date DESC LIMIT 2
),
this_week AS (SELECT scraped_date FROM weeks ORDER BY scraped_date DESC LIMIT 1),
last_week AS (SELECT scraped_date FROM weeks ORDER BY scraped_date ASC LIMIT 1)
SELECT
    cur.company,
    COUNT(*) AS net_new_postings
FROM job_postings cur
WHERE cur.scraped_date = (SELECT scraped_date FROM this_week)
  AND cur.source_id NOT IN (
        SELECT source_id FROM job_postings WHERE scraped_date = (SELECT scraped_date FROM last_week)
      )
GROUP BY cur.company
ORDER BY net_new_postings DESC
LIMIT 15;


-- 5. "Entry-level" honesty check: of postings whose TITLE says fresher/entry-level,
--    how many actually require 0 years in the DESCRIPTION vs. quietly asking for 1-3?
--    (This is the "only 12% of entry-level postings actually require 0 years" style stat.)
WITH latest AS (SELECT MAX(scraped_date) AS d FROM job_postings)
SELECT
    CASE
        WHEN description LIKE '%0-1 year%' OR description LIKE '%fresher%' OR description LIKE '%0 to 1 year%'
            THEN 'Genuinely 0-1 yrs'
        WHEN description LIKE '%1-3 year%' OR description LIKE '%2+ year%'
            THEN 'Actually wants 1-3+ yrs'
        ELSE 'Experience not specified'
    END AS actual_requirement,
    COUNT(*) AS n_postings,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct
FROM job_postings
WHERE scraped_date = (SELECT d FROM latest)
  AND (title LIKE '%fresher%' OR title LIKE '%entry%' OR title LIKE '%junior%')
GROUP BY actual_requirement
ORDER BY n_postings DESC;


-- 6. Postings volume trend over time, by role (the headcount pulse itself)
SELECT scraped_date, search_role, COUNT(*) AS postings
FROM job_postings
GROUP BY scraped_date, search_role
ORDER BY scraped_date, search_role;


-- 7. Which skill PAIRS co-occur most often (basic market-basket style query)
--    e.g. "SQL + Power BI" showing up together far more than "SQL + Python"
--    tells a fresher exactly what combo to prioritise learning.
WITH latest AS (SELECT MAX(scraped_date) AS d FROM job_postings)
SELECT
    a.skill AS skill_a,
    b.skill AS skill_b,
    COUNT(*) AS co_occurrences
FROM job_skills a
JOIN job_skills b ON a.job_posting_id = b.job_posting_id AND a.skill < b.skill
JOIN job_postings jp ON jp.id = a.job_posting_id
WHERE jp.scraped_date = (SELECT d FROM latest)
GROUP BY a.skill, b.skill
ORDER BY co_occurrences DESC
LIMIT 15;
