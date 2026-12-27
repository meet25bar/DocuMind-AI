"""PDF validation and page-preserving text extraction using PyMuPDF."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path

import pymupdf

logger = logging.getLogger(__name__)


@dataclass
class PageText:
    page_number: int  # 1-indexed PDF page number
    text: str
    raw_char_count: int


@dataclass
class ParsedPDF:
    path: Path
    title: str
    page_count: int
    file_size_mb: float
    pages: list[PageText]


def clean_text(text: str) -> str:
    """Clean extracted PDF text while preserving meaningful line breaks and structure."""
    if not text:
        return ""
    # Normalize unicode whitespace and zero-width chars
    text = text.replace("\u00a0", " ").replace("\u200b", "").replace("\ufeff", "")
    # Normalize Windows/CR newlines
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Remove repetitive header line on AICTE PDF pages to reduce embedding noise
    text = re.sub(
        r"AICTE Model Curriculum for UG Degree Course in Computer Science and Engineering\s*\(Artificial Intelligence and Data Science\s*\(AI&DS\)\)\s*",
        "",
        text,
        flags=re.IGNORECASE,
    )
    # Collapse excessive spaces/tabs within lines
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    # Remove isolated page-number-only lines at top/bottom when empty context
    cleaned_lines: list[str] = []
    blank_streak = 0
    for line in lines:
        if not line:
            blank_streak += 1
            if blank_streak <= 1:
                cleaned_lines.append("")
        else:
            blank_streak = 0
            cleaned_lines.append(line)
    # Repair hyphenated line breaks like "Algo-\nrithm" -> "Algorithm"
    joined = "\n".join(cleaned_lines).strip()
    joined = re.sub(r"([a-zA-Z])-\n([a-zA-Z])", r"\1\2", joined)
    return joined.strip()


def validate_pdf_bytes(data: bytes, max_size_mb: int = 50) -> None:
    """Validate uploaded PDF bytes before saving to disk."""
    if not data:
        raise ValueError("Uploaded file is empty.")
    size_mb = len(data) / (1024 * 1024)
    if size_mb > max_size_mb:
        raise ValueError(f"File size ({size_mb:.1f} MB) exceeds maximum limit of {max_size_mb} MB.")
    if not data.startswith(b"%PDF-"):
        raise ValueError("Invalid file format: file does not have a valid PDF header.")
    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
        if doc.page_count == 0:
            raise ValueError("PDF contains zero pages.")
        doc.close()
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(f"Corrupted or unreadable PDF file: {exc}") from exc


def parse_pdf(pdf_path: Path) -> ParsedPDF:
    """Extract cleaned text from each page of a PDF, preserving 1-based PDF page numbers."""
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    doc = pymupdf.open(str(pdf_path))
    try:
        page_count = doc.page_count
        meta_title = (doc.metadata or {}).get("title") or ""
        title = meta_title.strip() if meta_title.strip() else pdf_path.stem.replace("_", " ")
        pages: list[PageText] = []
        for idx in range(page_count):
            raw = doc[idx].get_text("text") or ""
            cleaned = clean_text(raw)
            pages.append(
                PageText(
                    page_number=idx + 1,
                    text=cleaned,
                    raw_char_count=len(raw),
                )
            )
    finally:
        doc.close()

    file_size_mb = round(pdf_path.stat().st_size / (1024 * 1024), 2)
    logger.info("Parsed %s: %d pages, %.2f MB", pdf_path.name, page_count, file_size_mb)
    return ParsedPDF(
        path=pdf_path,
        title=title,
        page_count=page_count,
        file_size_mb=file_size_mb,
        pages=pages,
    )
