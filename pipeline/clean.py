"""
pipeline/clean.py
-----------------
Cleans the raw jobs.json produced by the scraper and overwrites it with
a normalized version ready for embedding.

What this does:
  1. Strips all HTML tags from job descriptions (RemoteOK returns raw HTML)
  2. Collapses excess whitespace / newlines left behind after HTML removal
  3. Drops jobs whose cleaned description is too short to be useful (< 100 chars)
  4. Drops jobs with no title or company name
  5. Builds a single `text_for_embedding` field that combines the most
     signal-rich fields — this is what we'll pass to text-embedding-3-small

Run:
    python pipeline/clean.py
"""

import json
import re
from pathlib import Path
from bs4 import BeautifulSoup

# ── Config ────────────────────────────────────────────────────────────────────

DATA_PATH = Path(__file__).parent.parent / "data" / "jobs.json"
MIN_DESCRIPTION_CHARS = 100  # jobs shorter than this are usually noise


# ── Cleaning helpers ──────────────────────────────────────────────────────────

def strip_html(raw_html: str) -> str:
    """Remove HTML tags, decode entities, and return plain text."""
    if not raw_html:
        return ""
    # unescape first so &amp; → & before BeautifulSoup processes it
    import html as html_lib
    raw_html = html_lib.unescape(raw_html)
    soup = BeautifulSoup(raw_html, "html.parser")
    text = soup.get_text(separator=" ")
    # Replace non-breaking spaces (common in HTML) with regular spaces
    text = text.replace("\xa0", " ")
    # Remove Â artifacts — result of \xc2\xa0 (UTF-8 nbsp) being double-decoded
    text = re.sub(r"Â\s*", " ", text)
    # Collapse runs of whitespace / newlines into a single space
    text = re.sub(r"\s+", " ", text).strip()
    return text


def build_embedding_text(job: dict) -> str:
    """
    Combine the most informative fields into one string for embedding.
    Putting title and tags first biases the vector toward role + skills,
    which is exactly what we want when comparing against a resume.
    """
    parts = [
        f"Job Title: {job['title']}",
        f"Company: {job['company']}",
        f"Location: {job['location']}",
        f"Tags: {', '.join(job['tags'])}",
        f"Description: {job['description_clean']}",
    ]
    if job.get("salary_min") and job.get("salary_max"):
        parts.append(f"Salary: ${job['salary_min']:,} – ${job['salary_max']:,}")
    return "\n".join(parts)


def clean_job(raw: dict) -> dict | None:
    """
    Clean a single job record. Returns None if the record should be dropped.
    """
    # Drop records missing the most essential fields
    if not raw.get("title") or not raw.get("company"):
        return None

    description_clean = strip_html(raw.get("description", ""))

    # Drop jobs whose description is too short to carry useful signal
    if len(description_clean) < MIN_DESCRIPTION_CHARS:
        return None

    cleaned = {**raw, "description_clean": description_clean}
    cleaned["text_for_embedding"] = build_embedding_text(cleaned)
    return cleaned


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    """Clean raw jobs.json in place and print a summary + sample."""
    print("=== TechHire Intel — Data Cleaner ===\n")

    with open(DATA_PATH, encoding="utf-8") as f:
        raw_jobs: list[dict] = json.load(f)

    print(f"Loaded {len(raw_jobs)} raw jobs from {DATA_PATH}\n")

    cleaned_jobs: list[dict] = []
    dropped = 0

    for job in raw_jobs:
        result = clean_job(job)
        if result:
            cleaned_jobs.append(result)
        else:
            dropped += 1

    print(f"Kept  : {len(cleaned_jobs)}")
    print(f"Dropped: {dropped}  (missing fields or description too short)\n")

    # Overwrite jobs.json with the cleaned version
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(cleaned_jobs, f, indent=2, ensure_ascii=False)

    print(f"Saved cleaned jobs → {DATA_PATH}\n")

    # Show one cleaned example so you can verify it looks right
    sample = cleaned_jobs[0]
    print("── Sample cleaned job ──────────────────────────")
    print(f"Title   : {sample['title']}")
    print(f"Company : {sample['company']}")
    print(f"Tags    : {', '.join(sample['tags'][:6])}")
    print(f"Desc    : {sample['description_clean'][:200]}...")
    print(f"\nEmbedding text preview:\n{sample['text_for_embedding'][:400]}...")


if __name__ == "__main__":
    main()
