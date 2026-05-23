"""
OpenRouter LLM client.
Uses the OpenAI SDK pointed at OpenRouter's base URL.
Builds a RAG prompt from retrieved episodic chunks.
"""

from typing import List

from openai import AsyncOpenAI

from backend.config import get_settings


def _get_client() -> AsyncOpenAI:
    settings = get_settings()
    return AsyncOpenAI(
        api_key=settings.openrouter_api_key,
        base_url=settings.openrouter_base_url,
    )


def _build_rag_prompt(query: str, chunks: List[dict]) -> str:
    """Build a grounded RAG prompt from retrieved memory chunks."""
    context_blocks = []
    for i, chunk in enumerate(chunks, 1):
        doc = chunk.get("filename") or chunk.get("document_id", "unknown")
        score = chunk.get("final_score", 0)
        ts = chunk.get("created_at", "")
        if hasattr(ts, "strftime"):
            ts = ts.strftime("%Y-%m-%d")
        context_blocks.append(
            f"[Memory {i}] Source: {doc} | Date: {ts} | Score: {score:.3f}\n"
            f"{chunk['content']}"
        )

    context = "\n\n---\n\n".join(context_blocks)

    return f"""You are EpisodicRAG, an AI assistant that synthesizes research knowledge from episodic memory.

You have been given {len(chunks)} relevant memory chunks retrieved from a research knowledge base, ranked by a hybrid episodic score combining semantic similarity, temporal relevance, and context continuity.

## Retrieved Memory Chunks

{context}

---

## User Query

{query}

---

## Instructions

- Answer the user's query using ONLY the information provided in the memory chunks above.
- Cite the memory numbers (e.g., [Memory 1], [Memory 3]) when referencing specific information.
- Highlight connections and patterns across different memory chunks when relevant.
- If the memories reveal an evolution of ideas over time, note this temporal progression.
- If the retrieved memories are insufficient to answer confidently, say so clearly.
- Be concise, grounded, and insightful.

## Response"""


async def generate_response(query: str, chunks: List[dict]) -> str:
    """
    Generate a grounded LLM response using retrieved episodic chunks.

    Args:
        query:  The user's natural language query.
        chunks: Retrieved memory chunks with metadata.

    Returns:
        The LLM's synthesized response string.
    """
    settings = get_settings()

    if not chunks:
        return "No relevant memories were retrieved for this query. Please try rephrasing or uploading related documents."

    if not settings.openrouter_api_key:
        return "⚠️ OpenRouter API key not configured. Please add OPENROUTER_API_KEY to your .env file."

    client = _get_client()
    prompt = _build_rag_prompt(query, chunks)

    try:
        response = await client.chat.completions.create(
            model=settings.openrouter_model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1024,
            temperature=0.3,
        )
        return response.choices[0].message.content or "No response generated."
    except Exception as e:
        return f"⚠️ LLM synthesis error: {str(e)}"
