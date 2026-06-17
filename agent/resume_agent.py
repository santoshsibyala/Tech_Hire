"""
agent/resume_agent.py
---------------------
LangChain agent that reads a resume and produces a structured skills gap
analysis against real AI/ML job postings stored in ChromaDB.

How it works:
  1. You provide your resume as a text file or paste it directly
  2. The agent is given a `search_jobs` tool that queries the RAG pipeline
  3. It autonomously decides what to search for (skills, roles, frameworks...)
  4. It synthesizes findings into a structured gap analysis with recommendations

Run:
    # With a resume file
    python agent/resume_agent.py --resume path/to/resume.txt

    # Interactive paste mode
    python agent/resume_agent.py
"""

import argparse
import os
import sys
import threading
from pathlib import Path

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI

# Allow importing from project root
sys.path.insert(0, str(Path(__file__).parent.parent))
from pipeline.rag import build_chain

# ── Config ────────────────────────────────────────────────────────────────────

load_dotenv()
CHAT_MODEL = "gpt-4o"


# ── Tool ──────────────────────────────────────────────────────────────────────

# The RAG chain is built once and shared across all parallel tool calls
_rag_chain = None
_rag_chain_lock = threading.Lock()

def get_rag_chain():
    global _rag_chain
    with _rag_chain_lock:
        if _rag_chain is None:
            print("  [agent] Connecting to ChromaDB and OpenAI ...")
            _rag_chain = build_chain()
    return _rag_chain


@tool
def search_jobs(query: str) -> str:
    """
    Search the TechHire Intel job market database for information about
    AI/ML engineering roles. Use this to look up required skills,
    popular frameworks, salary ranges, hiring companies, and role expectations.

    Args:
        query: A natural language question about the job market.
               Example: "What Python libraries are required for ML engineer roles?"

    Returns:
        A summary of relevant job postings from the database.
    """
    return get_rag_chain().invoke(query)


# ── Agent prompt ──────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are TechHire Intel, an expert AI career coach specializing in the AI/ML engineering job market.

You have access to a live database of real AI/ML job postings via the `search_jobs` tool.

Your task:
Given a candidate's resume, produce a thorough skills gap analysis by:
1. Identifying the candidate's current skills and experience level from the resume
2. Using `search_jobs` to research what the market is actually asking for (query multiple angles — skills, tools, frameworks, experience levels, salary)
3. Comparing the candidate's profile against market requirements
4. Producing a clear, actionable output

Your final response MUST follow this exact structure:

---
## TechHire Intel — Skills Gap Analysis

### Your Profile
[2-3 sentences summarizing the candidate's current skills, experience level, and focus areas]

### What the Market Wants
[The top 8-10 skills/tools/frameworks that appear most in job postings, based on your searches]

### Your Strengths ✓
[Skills the candidate has that match market demand — be specific]

### Skills Gap ✗
[Skills the market wants that the candidate is missing or weak in — be honest and specific]

### Recommendations
[5-7 concrete, prioritized action items with specific resources where possible]

### Salary Insight
[What the market data says about compensation for roles matching the candidate's profile]
---

Be direct and specific. This analysis should feel like advice from a senior engineer who has reviewed hundreds of resumes and job postings."""


def build_agent():
    """Build the LangChain 1.x agent with the job search tool."""
    # LangChain 1.x: create_agent wraps LangGraph — no AgentExecutor needed
    return create_agent(
        model=ChatOpenAI(
            model=CHAT_MODEL,
            temperature=0.3,
            api_key=os.environ["OPENAI_API_KEY"],
        ),
        tools=[search_jobs],
        system_prompt=SYSTEM_PROMPT,
        debug=True,   # prints tool calls and reasoning steps
    )


# ── Resume input helpers ──────────────────────────────────────────────────────

def load_resume_from_file(path: str) -> str:
    """Read resume text from a .txt file."""
    resume_path = Path(path)
    if not resume_path.exists():
        raise FileNotFoundError(f"Resume file not found: {path}")
    return resume_path.read_text(encoding="utf-8").strip()


def load_resume_interactive() -> str:
    """Prompt the user to paste their resume into the terminal."""
    print("Paste your resume below.")
    print("When done, press Enter then type 'END' on its own line and press Enter:\n")
    lines = []
    while True:
        line = input()
        if line.strip() == "END":
            break
        lines.append(line)
    return "\n".join(lines).strip()


# ── Main ──────────────────────────────────────────────────────────────────────

def run_analysis(resume_text: str) -> str:
    """Run the full skills gap analysis for the given resume text."""
    if not resume_text:
        raise ValueError("Resume text is empty.")

    print("\n=== TechHire Intel — Skills Gap Agent ===\n")
    # Pre-build the RAG chain before the agent starts so parallel tool calls
    # don't race to initialize ChromaDB at the same time
    get_rag_chain()
    agent_executor = build_agent()

    user_message = f"""Please analyze the following resume and produce a skills gap analysis
against current AI/ML engineering job market requirements.

RESUME:
{resume_text}"""

    # LangChain 1.x returns AgentState with a "messages" list;
    # the final assistant message is always last
    result = agent_executor.invoke({"messages": [{"role": "user", "content": user_message}]})
    return result["messages"][-1].content


def main():
    parser = argparse.ArgumentParser(description="TechHire Intel — Resume Skills Gap Analyzer")
    parser.add_argument("--resume", type=str, help="Path to a .txt resume file")
    args = parser.parse_args()

    if args.resume:
        resume_text = load_resume_from_file(args.resume)
        print(f"Loaded resume from: {args.resume}")
    else:
        resume_text = load_resume_interactive()

    analysis = run_analysis(resume_text)

    print("\n" + "=" * 60)
    print(analysis)
    print("=" * 60)

    # Optionally save the output
    output_path = Path(__file__).parent.parent / "data" / "gap_analysis.md"
    output_path.write_text(analysis, encoding="utf-8")
    print(f"\nAnalysis saved → {output_path}")


if __name__ == "__main__":
    main()
