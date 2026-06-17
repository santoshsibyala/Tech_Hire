"""
scrape_jobs.py
--------------
Fetches AI/ML engineer job postings from the RemoteOK public JSON API
and saves them as a normalized list to data/jobs.json.

Why RemoteOK?
  - Free, public API — no auth, no browser automation required
  - Returns structured JSON (title, description, tags, salary, company, etc.)
  - Covers remote AI/ML/Python roles globally

Run:
    python scraper/scrape_jobs.py
"""

import json
import time
import requests
from pathlib import Path
from datetime import datetime, timezone

# ── Config ────────────────────────────────────────────────────────────────────

OUTPUT_PATH = Path(__file__).parent.parent / "data" / "jobs.json"

# RemoteOK API endpoint — append a tag to filter results
REMOTEOK_API = "https://remoteok.com/api"

# Tags to query; each request returns jobs for that tag.
# Grouped by role type so we cover the full spectrum of AI engineering roles:
TAGS = [
    # ── Core AI/ML ──────────────────────────────────
    "ai", "machine-learning", "llm", "deep-learning",
    # ── AI Frontend ─────────────────────────────────
    "react", "typescript", "frontend",
    # ── AI Backend ──────────────────────────────────
    "python", "nodejs", "backend",
    # ── AI Fullstack ────────────────────────────────
    "full-stack",
]

# Polite delay between requests (RemoteOK asks for >= 1s)
REQUEST_DELAY = 1.5

HEADERS = {
    # RemoteOK blocks requests without a User-Agent header
    "User-Agent": "TechHire-Intel-Scraper/1.0 (portfolio project; contact: your@email.com)"
}


# ── Scraper ───────────────────────────────────────────────────────────────────

def fetch_jobs_for_tag(tag: str) -> list[dict]:
    """Fetch job listings from RemoteOK for a single tag."""
    url = f"{REMOTEOK_API}?tag={tag}"
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"  [warn] Failed to fetch tag '{tag}': {e}")
        return []

    data = response.json()

    # RemoteOK always prepends a legal notice object as the first element — skip it
    jobs = [item for item in data if isinstance(item, dict) and "id" in item]
    return jobs


def normalize_job(raw: dict, source_tag: str) -> dict:
    """
    Extract only the fields we care about from a raw RemoteOK job object.
    Keeps the schema consistent regardless of which tag fetched the job.
    """
    return {
        "id": str(raw.get("id", "")),
        "title": raw.get("position", ""),
        "company": raw.get("company", ""),
        "location": raw.get("location", "Remote"),
        "tags": raw.get("tags", []),
        "description": raw.get("description", ""),
        "salary_min": raw.get("salary_min"),
        "salary_max": raw.get("salary_max"),
        "url": raw.get("url", ""),
        "date_posted": raw.get("date", ""),
        "source": "remoteok",
        "source_tag": source_tag,
        "scraped_at": datetime.now(timezone.utc).isoformat(),
    }


def scrape_all_tags() -> list[dict]:
    """Fetch jobs across all configured tags, deduplicate by job ID."""
    seen_ids: set[str] = set()
    all_jobs: list[dict] = []

    for tag in TAGS:
        print(f"Fetching tag: {tag} ...")
        raw_jobs = fetch_jobs_for_tag(tag)

        for raw in raw_jobs:
            job = normalize_job(raw, source_tag=tag)
            if job["id"] and job["id"] not in seen_ids:
                seen_ids.add(job["id"])
                all_jobs.append(job)

        print(f"  → {len(raw_jobs)} fetched, {len(all_jobs)} unique so far")
        time.sleep(REQUEST_DELAY)

    return all_jobs


def save_jobs(jobs: list[dict]) -> None:
    """Write the job list to data/jobs.json, creating the directory if needed."""
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(jobs, f, indent=2, ensure_ascii=False)
    print(f"\nSaved {len(jobs)} jobs → {OUTPUT_PATH}")


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=== TechHire Intel — Job Scraper ===\n")
    jobs = scrape_all_tags()

    if not jobs:
        print("\n[error] No jobs collected. Check your internet connection or the API.")
    else:
        save_jobs(jobs)
        print("\nSample job:")
        sample = jobs[0]
        print(f"  Title   : {sample['title']}")
        print(f"  Company : {sample['company']}")
        print(f"  Tags    : {', '.join(sample['tags'][:5])}")
        print(f"  URL     : {sample['url']}")
