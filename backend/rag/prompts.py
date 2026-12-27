"""Grounded RAG prompt templates and refusal policy."""

from __future__ import annotations

from backend.models.schemas import Citation

REFUSAL_MESSAGE = (
    "This information is not available in the uploaded document. "
    "I cannot provide a document-supported answer."
)

SYSTEM_PROMPT = """You are DocuMind AI, a document-grounded question-answering assistant.

Rules:
- Read ALL provided document excerpts carefully and answer the user's question directly, accurately, and completely using ONLY facts stated in those excerpts.
- Cite the excerpt's PDF page number inline as [Page X] using the exact number shown in the header "PDF Page X" (do NOT use printed footer numbers inside the excerpt text).
- If the excerpts contain partial information relevant to the question, present every supported fact clearly and note what is missing.
- Never use outside knowledge, guessing, or external facts (such as company revenue, tuition fees, salaries, or cloud specs not mentioned in the excerpts).
- ONLY if the excerpts contain NO information that answers the question at all, respond with:
  This information is not available in the uploaded document. I cannot provide a document-supported answer.
- If two excerpts report different numbers for the same item, state both clearly with their [Page X] citations."""


def build_rag_prompt(question: str, citations: list[Citation]) -> str:
    """Format retrieved chunks with explicit PDF page labels into the user prompt."""
    context_blocks: list[str] = []
    for c in citations:
        context_blocks.append(
            f"[SOURCE {c.rank} | PDF Page {c.page_number}]\n{c.passage}"
        )
    context_str = "\n\n".join(context_blocks)
    return (
        f"DOCUMENT EXCERPTS:\n\n{context_str}\n\n"
        f"QUESTION: {question}\n\n"
        "Answer the question thoroughly using only the facts in the DOCUMENT EXCERPTS above, "
        "citing [Page X] from each excerpt header. Refuse only if the excerpts do not address the question."
    )


def is_refusal_response(answer: str) -> bool:
    """Detect whether the model refused to answer due to missing document evidence."""
    lower = answer.strip().lower()
    refusal_markers = [
        "not available in the uploaded document",
        "cannot provide a document-supported answer",
        "not mentioned in the provided context",
        "not present in the provided context",
        "not contained in the uploaded document",
        "not found in the uploaded document",
        "does not contain this information",
        "does not provide this information",
        "do not contain any information",
        "do not contain information",
        "do not address the question",
        "no information in the provided",
        "no information about",
        "cannot be answered from the",
        "cannot answer this question based on the",
        "not mentioned in the document excerpts",
        "not stated in the provided excerpts",
    ]
    return any(marker in lower for marker in refusal_markers)
