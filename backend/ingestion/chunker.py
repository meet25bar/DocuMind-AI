"""Configurable page-preserving token-aware text chunker."""

from __future__ import annotations

import re
from dataclasses import dataclass, asdict

from backend.ingestion.pdf_parser import PageText


@dataclass
class DocumentChunk:
    chunk_id: str
    doc_id: str
    document_name: str
    page_number: int
    chunk_index: int
    text: str
    token_estimate: int

    def to_dict(self) -> dict:
        return asdict(self)


def estimate_tokens(text: str) -> int:
    """Fast, offline token approximation (~0.75 words/token -> ~1.33 tokens/word)."""
    words = len(text.split())
    return max(1, int(round(words * 1.33)))


def _split_into_words_with_breaks(text: str) -> list[str]:
    """Split text into paragraph-aware sentence/line units for clean chunk boundaries."""
    # Prefer paragraph breaks first, then lines
    blocks = re.split(r"\n{2,}", text.strip())
    units: list[str] = []
    for block in blocks:
        block = block.strip()
        if not block:
            continue
        if estimate_tokens(block) <= 180:
            units.append(block)
        else:
            # Break long blocks into sentences/lines
            sentences = re.split(r"(?<=[.!?])\s+|\n", block)
            for s in sentences:
                s = s.strip()
                if s:
                    units.append(s)
    return units


def chunk_pages(
    pages: list[PageText],
    doc_id: str,
    document_name: str,
    chunk_size_tokens: int = 500,
    chunk_overlap_tokens: int = 100,
) -> list[DocumentChunk]:
    """Split extracted PDF pages into overlapping chunks while preserving exact page metadata.

    Each chunk strictly belongs to a single PDF page number so citations never point
    to an ambiguous or fabricated page range. If a page is very short (e.g. a cover
    page or blank divider), near-empty divider pages (< 3 words) are skipped.
    """
    if chunk_size_tokens < 50:
        raise ValueError("chunk_size_tokens must be >= 50")
    if chunk_overlap_tokens < 0 or chunk_overlap_tokens >= chunk_size_tokens:
        raise ValueError("chunk_overlap_tokens must be >= 0 and < chunk_size_tokens")

    target_words = max(40, int(round(chunk_size_tokens / 1.33)))
    overlap_words = int(round(chunk_overlap_tokens / 1.33))

    chunks: list[DocumentChunk] = []
    global_idx = 0

    for page in pages:
        text = page.text.strip()
        if not text:
            continue
        words = text.split()
        # Skip meaningless divider/blank pages containing only a lone page number
        if len(words) < 3 or (len(words) <= 2 and all(w.isdigit() for w in words)):
            continue

        # Fast path: entire page fits within target chunk size
        if len(words) <= target_words:
            chunk_id = f"{doc_id}_p{page.page_number}_c{global_idx}"
            chunks.append(
                DocumentChunk(
                    chunk_id=chunk_id,
                    doc_id=doc_id,
                    document_name=document_name,
                    page_number=page.page_number,
                    chunk_index=global_idx,
                    text=text,
                    token_estimate=estimate_tokens(text),
                )
            )
            global_idx += 1
            continue

        # Sliding window over structured units (sentence/paragraph-aligned where possible)
        units = _split_into_words_with_breaks(text)
        unit_texts: list[str] = []
        current_words = 0

        for unit in units:
            u_words = unit.split()
            if not u_words:
                continue
            # If a single unit exceeds target_words, flush and slice it directly
            if len(u_words) > target_words:
                if unit_texts:
                    joined = "\n".join(unit_texts).strip()
                    chunks.append(
                        DocumentChunk(
                            chunk_id=f"{doc_id}_p{page.page_number}_c{global_idx}",
                            doc_id=doc_id,
                            document_name=document_name,
                            page_number=page.page_number,
                            chunk_index=global_idx,
                            text=joined,
                            token_estimate=estimate_tokens(joined),
                        )
                    )
                    global_idx += 1
                    unit_texts = []
                    current_words = 0

                step = max(1, target_words - overlap_words)
                for start in range(0, len(u_words), step):
                    slice_text = " ".join(u_words[start : start + target_words]).strip()
                    if not slice_text:
                        continue
                    chunks.append(
                        DocumentChunk(
                            chunk_id=f"{doc_id}_p{page.page_number}_c{global_idx}",
                            doc_id=doc_id,
                            document_name=document_name,
                            page_number=page.page_number,
                            chunk_index=global_idx,
                            text=slice_text,
                            token_estimate=estimate_tokens(slice_text),
                        )
                    )
                    global_idx += 1
                    if start + target_words >= len(u_words):
                        break
                continue

            if current_words + len(u_words) > target_words and unit_texts:
                joined = "\n".join(unit_texts).strip()
                chunks.append(
                    DocumentChunk(
                        chunk_id=f"{doc_id}_p{page.page_number}_c{global_idx}",
                        doc_id=doc_id,
                        document_name=document_name,
                        page_number=page.page_number,
                        chunk_index=global_idx,
                        text=joined,
                        token_estimate=estimate_tokens(joined),
                    )
                )
                global_idx += 1

                # Retain trailing units up to overlap_words
                retained: list[str] = []
                ret_words = 0
                for prev in reversed(unit_texts):
                    pw = len(prev.split())
                    if ret_words + pw > overlap_words and retained:
                        break
                    retained.insert(0, prev)
                    ret_words += pw
                unit_texts = retained
                current_words = ret_words

            unit_texts.append(unit)
            current_words += len(u_words)

        if unit_texts:
            joined = "\n".join(unit_texts).strip()
            # Avoid creating a tiny duplicate tail chunk
            if not chunks or chunks[-1].page_number != page.page_number or len(joined.split()) >= max(20, overlap_words // 2):
                chunks.append(
                    DocumentChunk(
                        chunk_id=f"{doc_id}_p{page.page_number}_c{global_idx}",
                        doc_id=doc_id,
                        document_name=document_name,
                        page_number=page.page_number,
                        chunk_index=global_idx,
                        text=joined,
                        token_estimate=estimate_tokens(joined),
                    )
                )
                global_idx += 1

    return chunks
