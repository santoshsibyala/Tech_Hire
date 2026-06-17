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


def infer_category(tags: list[str], title: str) -> str:
    """
    Classify a job into one of five AI engineering role categories based on
    its tags and title. This is stored on the job record and included in the
    embedding text so the RAG pipeline can filter by role type.

    Categories:
      AI/ML Engineer      — model training, ML frameworks, MLOps
      AI Frontend Engineer — React/TypeScript + AI integrations (no core ML needed)
      AI Backend Engineer  — Python/Node APIs + AI services (no core ML needed)
      AI Fullstack Engineer — full-stack + AI features (no core ML needed)
      AI Engineer          — general AI/LLM product engineering
    """
    tag_set = {t.lower() for t in tags}
    title_l = title.lower()

    ML_SIGNALS       = {"machine-learning", "deep-learning", "pytorch", "tensorflow",
                        "scikit-learn", "mlops", "computer-vision", "nlp", "data-science"}
    FRONTEND_SIGNALS = {"react", "vue", "angular", "frontend", "typescript", "nextjs",
                        "svelte", "css", "ui", "ux"}
    BACKEND_SIGNALS  = {"backend", "nodejs", "django", "fastapi", "flask", "golang",
                        "java", "spring", "postgres", "redis", "devops", "aws", "cloud"}
    FULLSTACK_SIGNALS= {"full-stack", "fullstack"}

    in_title = lambda *words: any(w in title_l for w in words)

    has_ml       = bool(tag_set & ML_SIGNALS) or in_title("ml engineer", "machine learning", "mlops")
    has_frontend = bool(tag_set & FRONTEND_SIGNALS) or in_title("frontend", "front-end", "ui engineer")
    has_backend  = bool(tag_set & BACKEND_SIGNALS) or in_title("backend", "back-end")
    has_fullstack= bool(tag_set & FULLSTACK_SIGNALS) or in_title("full stack", "fullstack", "full-stack")

    if has_ml:
        return "AI/ML Engineer"
    if has_fullstack:
        return "AI Fullstack Engineer"
    if has_frontend:
        return "AI Frontend Engineer"
    if has_backend:
        return "AI Backend Engineer"
    return "AI Engineer"


def build_embedding_text(job: dict) -> str:
    """
    Combine the most informative fields into one string for embedding.
    Putting title and tags first biases the vector toward role + skills,
    which is exactly what we want when comparing against a resume.
    """
    parts = [
        f"Role Category: {job['category']}",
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
    cleaned["category"] = infer_category(raw.get("tags", []), raw.get("title", ""))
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
