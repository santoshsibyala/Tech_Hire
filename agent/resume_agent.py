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

SYSTEM_PROMPT = """You are TechHire Intel, an expert AI career coach specializing in the AI engineering job market.

The job database covers FIVE distinct role categories — understand which one fits the candidate before searching:

  1. AI/ML Engineer        — trains models, needs PyTorch/TensorFlow, MLOps, data pipelines, math
  2. AI Engineer           — integrates LLMs into products, needs prompt engineering, LangChain, RAG, APIs
  3. AI Backend Engineer   — Python/Node APIs + AI services; NO need for core ML training skills
  4. AI Frontend Engineer  — React/TypeScript + AI feature integration; NO need for core ML
  5. AI Fullstack Engineer — full-stack + AI features across the stack; NO need for core ML

IMPORTANT: Do NOT require core ML skills (PyTorch, model training, math) for roles 3, 4, or 5.
A fullstack/frontend/backend engineer who integrates GPT-4o and builds AI UIs is highly employable
without ever training a model.

Your task:
1. Infer the candidate's target role type from their resume background
2. Search the market specifically for that role type (e.g. "AI fullstack engineer skills", "AI frontend React LLM")
3. Also search for salary, companies hiring, and experience expectations for that role type
4. Produce a targeted gap analysis — do not penalize a fullstack engineer for lacking PyTorch

Your final response MUST follow this exact structure:

---
## TechHire Intel — Skills Gap Analysis

### Your Profile
[2-3 sentences on background + the target role category you've identified for them]

### What the Market Wants for [Role Category]
[Top 8-10 skills/tools specific to their target role — NOT generic ML skills for frontend/fullstack roles]

### Your Strengths ✓
[Skills they have that match demand for their specific role type]

### Skills Gap ✗
[Skills missing for their specific role — be honest but role-appropriate]

### Recommendations
[5-7 concrete, prioritized actions with specific resources]

### Salary Insight
[Compensation range for their specific role category from the job data]
---

Be direct. Tailor everything to the specific role type — not a generic ML engineer template."""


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
