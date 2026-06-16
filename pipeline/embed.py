"""
pipeline/embed.py
-----------------
Embeds every job in data/jobs.json into a local ChromaDB collection using
OpenAI's text-embedding-3-small model.

What this does:
  1. Reads cleaned jobs from data/jobs.json (produced by pipeline/clean.py)
  2. Sends each job's `text_for_embedding` field to OpenAI in batches
  3. Stores the resulting vectors + metadata in a persistent ChromaDB collection
  4. Safe to re-run — skips jobs that are already in the collection

Run:
    python pipeline/embed.py
"""

import json
import os
import time
from pathlib import Path

import chromadb
from dotenv import load_dotenv
from openai import OpenAI

# ── Config ────────────────────────────────────────────────────────────────────

load_dotenv()

DATA_PATH   = Path(__file__).parent.parent / "data" / "jobs.json"
CHROMA_DIR  = Path(__file__).parent.parent / "chroma_db"
COLLECTION  = "job_postings"
EMBED_MODEL = "text-embedding-3-small"
BATCH_SIZE  = 50   # number of jobs to embed per API call (max 2048 for this model)
REQUEST_DELAY = 0.5  # seconds between batches — stays well within rate limits


# ── Helpers ───────────────────────────────────────────────────────────────────

def get_embeddings(client: OpenAI, texts: list[str]) -> list[list[float]]:
    """Call OpenAI Embeddings API for a batch of texts."""
    response = client.embeddings.create(
        model=EMBED_MODEL,
        input=texts,
    )
    # Results come back in the same order as the input
    return [item.embedding for item in response.data]


def build_metadata(job: dict) -> dict:
    """
    Extract fields to store alongside each vector in ChromaDB.
    These are returned with every similarity search result so the RAG
    pipeline can show the user title, company, URL, etc. without needing
    to look up the original JSON.
    ChromaDB metadata values must be str, int, float, or bool — no lists/None.
    """
    return {
        "title":      job.get("title", ""),
        "company":    job.get("company", ""),
        "location":   job.get("location", ""),
        "url":        job.get("url", ""),
        "tags":       ", ".join(job.get("tags", [])),  # list → comma string
        "salary_min": job.get("salary_min") or 0,
        "salary_max": job.get("salary_max") or 0,
        "date_posted": job.get("date_posted", ""),
        "source":     job.get("source", "remoteok"),
    }


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    print("=== TechHire Intel — Embedder ===\n")

    # Load cleaned jobs
    with open(DATA_PATH, encoding="utf-8") as f:
        jobs: list[dict] = json.load(f)
    print(f"Loaded {len(jobs)} jobs from {DATA_PATH}")

    # Connect to (or create) a persistent local ChromaDB
    chroma = chromadb.PersistentClient(path=str(CHROMA_DIR))
    collection = chroma.get_or_create_collection(
        name=COLLECTION,
        # cosine similarity is best for semantic text search
        metadata={"hnsw:space": "cosine"},
    )
    print(f"ChromaDB collection '{COLLECTION}' — {collection.count()} docs already stored\n")

    # Find which job IDs are already embedded so we can skip them
    existing_ids: set[str] = set()
    if collection.count() > 0:
        existing_ids = set(collection.get(include=[])["ids"])

    new_jobs = [j for j in jobs if j["id"] not in existing_ids]
    print(f"Jobs to embed: {len(new_jobs)}  (skipping {len(existing_ids)} already stored)\n")

    if not new_jobs:
        print("Nothing to do — all jobs are already embedded.")
        return

    openai_client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])

    total_embedded = 0

    # Process in batches to stay within API rate limits
    for batch_start in range(0, len(new_jobs), BATCH_SIZE):
        batch = new_jobs[batch_start : batch_start + BATCH_SIZE]
        batch_num = batch_start // BATCH_SIZE + 1
        total_batches = -(-len(new_jobs) // BATCH_SIZE)  # ceiling division
        print(f"Embedding batch {batch_num}/{total_batches} ({len(batch)} jobs) ...")

        texts     = [j["text_for_embedding"] for j in batch]
        ids       = [j["id"]                 for j in batch]
        metadatas = [build_metadata(j)        for j in batch]

        vectors = get_embeddings(openai_client, texts)

        collection.add(
            ids=ids,
            embeddings=vectors,
            documents=texts,       # store the raw text too for easy retrieval
            metadatas=metadatas,
        )

        total_embedded += len(batch)
        print(f"  ✓ {total_embedded} jobs embedded so far")
        time.sleep(REQUEST_DELAY)

    print(f"\nDone. ChromaDB collection '{COLLECTION}' now holds {collection.count()} documents.")
    print(f"Stored at: {CHROMA_DIR.resolve()}")

    # Quick sanity-check query
    print("\n── Sanity check — semantic search for 'LLM engineer' ──")
    test_vector = get_embeddings(openai_client, ["LLM engineer"])[0]
    results = collection.query(query_embeddings=[test_vector], n_results=3)
    for i, meta in enumerate(results["metadatas"][0], 1):
        print(f"  {i}. {meta['title']} @ {meta['company']}")


if __name__ == "__main__":
    main()
