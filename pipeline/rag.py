"""
pipeline/rag.py
---------------
RAG (Retrieval-Augmented Generation) query pipeline over the ChromaDB
job postings collection.

How it works:
  1. Takes a natural language question about the job market
  2. Embeds the question using text-embedding-3-small (same model as the DB)
  3. Retrieves the top-k most semantically similar job postings from ChromaDB
  4. Passes those postings as context to GPT-4o
  5. Returns an answer grounded in real job data — not hallucinated

Run interactively:
    python pipeline/rag.py

Or import and call ask() from other scripts (e.g. the agent):
    from pipeline.rag import ask
    answer = ask("What Python skills are most in demand?")
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough

# ── Config ────────────────────────────────────────────────────────────────────

load_dotenv()

CHROMA_DIR  = Path(__file__).parent.parent / "chroma_db"
COLLECTION  = "job_postings"
EMBED_MODEL = "text-embedding-3-small"
CHAT_MODEL  = "gpt-4o"
TOP_K       = 8   # number of job postings to retrieve per query


# ── Prompt ────────────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are TechHire Intel, a job market analyst specializing in AI/ML engineering roles.

Answer the user's question using ONLY the job postings provided below as context.
Be specific — cite company names, required skills, and salary ranges when the data supports it.
If the context does not contain enough information to answer, say so clearly.

Job postings context:
{context}"""

prompt = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", "{question}"),
])


# ── RAG chain ─────────────────────────────────────────────────────────────────

def build_chain():
    """
    Builds and returns the LangChain RAG chain.
    Called once and reused — avoids reconnecting to ChromaDB on every query.
    """
    embeddings = OpenAIEmbeddings(
        model=EMBED_MODEL,
        api_key=os.environ["OPENAI_API_KEY"],
    )

    vector_store = Chroma(
        collection_name=COLLECTION,
        embedding_function=embeddings,
        persist_directory=str(CHROMA_DIR),
    )

    # Retriever: fetches top-k job docs by cosine similarity
    retriever = vector_store.as_retriever(search_kwargs={"k": TOP_K})

    llm = ChatOpenAI(
        model=CHAT_MODEL,
        temperature=0.2,   # low temp = factual, grounded answers
        api_key=os.environ["OPENAI_API_KEY"],
    )

    def format_docs(docs) -> str:
        """Concatenate retrieved job documents into a single context block."""
        formatted = []
        for i, doc in enumerate(docs, 1):
            meta = doc.metadata
            salary = ""
            if meta.get("salary_min") and meta["salary_min"] > 0:
                salary = f" | Salary: ${meta['salary_min']:,}–${meta['salary_max']:,}"
            formatted.append(
                f"[Job {i}] {meta.get('title', 'N/A')} @ {meta.get('company', 'N/A')}"
                f"{salary}\n"
                f"Tags: {meta.get('tags', '')}\n"
                f"{doc.page_content[:600]}"  # cap at 600 chars to stay within context
            )
        return "\n\n---\n\n".join(formatted)

    # LCEL chain: retrieve → format → prompt → LLM → parse
    chain = (
        {"context": retriever | format_docs, "question": RunnablePassthrough()}
        | prompt
        | llm
        | StrOutputParser()
    )

    return chain


def ask(question: str, chain=None) -> str:
    """
    Ask a natural language question about the job market.
    Pass an existing chain to avoid rebuilding on every call.
    """
    if chain is None:
        chain = build_chain()
    return chain.invoke(question)


# ── Interactive CLI ───────────────────────────────────────────────────────────

DEMO_QUESTIONS = [
    "What are the most in-demand skills for AI/ML engineer roles?",
    "What salary ranges are offered for machine learning positions?",
    "Which companies are hiring for LLM or generative AI roles?",
]

def main() -> None:
    print("=== TechHire Intel — RAG Query Pipeline ===\n")
    print("Building RAG chain (connecting to ChromaDB + OpenAI) ...")
    chain = build_chain()
    print("Ready.\n")

    # Run the demo questions first to show it working
    print("── Demo queries ────────────────────────────────────────────\n")
    for question in DEMO_QUESTIONS:
        print(f"Q: {question}")
        answer = ask(question, chain)
        print(f"A: {answer}\n")
        print("─" * 60 + "\n")

    # Then drop into interactive mode
    print("── Interactive mode (type 'quit' to exit) ──────────────────\n")
    while True:
        question = input("Your question: ").strip()
        if question.lower() in ("quit", "exit", "q"):
            break
        if not question:
            continue
        print(f"\n{ask(question, chain)}\n")


if __name__ == "__main__":
    main()
