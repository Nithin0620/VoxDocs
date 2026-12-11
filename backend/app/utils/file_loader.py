"""PDF loading and token-aware, sentence-boundary chunking for RAG."""
import logging
import re
from typing import List, Tuple

from app import config

logger = logging.getLogger(__name__)

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+|\n{2,}")


_encoding = None
_encoding_attempted = False


def _get_encoding():
    """Lazily load a tiktoken encoding, returning ``None`` when unavailable."""
    global _encoding, _encoding_attempted
    if not _encoding_attempted:
        _encoding_attempted = True
        try:
            import tiktoken

            _encoding = tiktoken.get_encoding(config.TOKEN_ENCODING)
        except Exception:  # pragma: no cover - optional dependency
            _encoding = None
    return _encoding


def count_tokens(text: str) -> int:
    """Count tokens using tiktoken, falling back to a ~4 chars/token heuristic."""
    if not text:
        return 0
    encoding = _get_encoding()
    if encoding is not None:
        return len(encoding.encode(text))
    return max(1, len(text) // 4)


class PDFLoader:
    """Loads and extracts text from PDF files."""

    @staticmethod
    def extract_pages_from_pdf(file_path: str) -> List[Tuple[int, str]]:
        """Return ``(page_number, text)`` pairs (1-based page numbers)."""
        try:
            import pdfplumber
        except ImportError as exc:  # pragma: no cover
            logger.error("pdfplumber not installed.")
            raise ImportError("pdfplumber is required for PDF extraction") from exc

        pages: List[Tuple[int, str]] = []
        try:
            with pdfplumber.open(file_path) as pdf:
                for page_number, page in enumerate(pdf.pages, start=1):
                    text = (page.extract_text() or "").strip()
                    if text:
                        pages.append((page_number, text))
        except Exception as exc:
            logger.error("Error extracting text from PDF: %s", exc)
            raise ValueError(f"Failed to extract text from PDF: {exc}") from exc
        return pages

    @staticmethod
    def extract_text_from_pdf(file_path: str) -> str:
        """Extract the full text from a PDF (pages joined by newlines)."""
        pages = PDFLoader.extract_pages_from_pdf(file_path)
        return "\n".join(text for _, text in pages).strip()

    @staticmethod
    def validate_pdf_file(file_path: str) -> bool:
        try:
            import pdfplumber

            with pdfplumber.open(file_path) as pdf:
                return len(pdf.pages) > 0
        except Exception:
            return False


class TokenChunker:
    """Splits text into overlapping, sentence-aware token windows."""

    @staticmethod
    def _split_units(text: str, chunk_size_tokens: int) -> List[str]:
        """Split text into sentence units, breaking over-long sentences by words."""
        units: List[str] = []
        for raw in _SENTENCE_SPLIT.split(text):
            part = raw.strip()
            if not part:
                continue
            if count_tokens(part) <= chunk_size_tokens:
                units.append(part)
                continue
            group: List[str] = []
            group_tokens = 0
            for word in part.split():
                word_tokens = count_tokens(word)
                if group and group_tokens + word_tokens > chunk_size_tokens:
                    units.append(" ".join(group))
                    group = []
                    group_tokens = 0
                group.append(word)
                group_tokens += word_tokens
            if group:
                units.append(" ".join(group))
        return units

    @staticmethod
    def chunk_text(
        text: str,
        chunk_size_tokens: int = None,
        overlap_tokens: int = None,
    ) -> List[str]:
        """Chunk ``text`` into token windows with overlap and sentence bounds."""
        chunk_size = max(1, chunk_size_tokens or config.CHUNK_SIZE_TOKENS)
        overlap = overlap_tokens if overlap_tokens is not None else config.CHUNK_OVERLAP_TOKENS
        overlap = max(0, min(overlap, chunk_size - 1))

        if not text or not text.strip():
            return []

        units = TokenChunker._split_units(text, chunk_size)
        if not units:
            return []
        token_counts = [count_tokens(unit) for unit in units]

        chunks: List[str] = []
        index = 0
        total = len(units)
        while index < total:
            end = index
            used = 0
            while end < total and (used + token_counts[end] <= chunk_size or end == index):
                used += token_counts[end]
                end += 1

            chunk = " ".join(units[index:end]).strip()
            if chunk:
                chunks.append(chunk)

            if end >= total:
                break

            # Carry a suffix of the current chunk into the next window.
            start = end
            carried = 0
            cursor = end - 1
            while cursor > index and carried + token_counts[cursor] <= overlap:
                carried += token_counts[cursor]
                start = cursor
                cursor -= 1

            # Guarantee forward progress to avoid an infinite loop.
            index = max(start, index + 1)

        return chunks

    @staticmethod
    def chunk_pages(
        pages: List[Tuple[int, str]],
        filename: str,
        chunk_size_tokens: int = None,
        overlap_tokens: int = None,
    ) -> List[Tuple[str, dict]]:
        """Chunk a list of ``(page, text)`` pairs, preserving page numbers."""
        results: List[Tuple[str, dict]] = []
        chunk_index = 0
        for page_number, page_text in pages:
            for chunk in TokenChunker.chunk_text(page_text, chunk_size_tokens, overlap_tokens):
                results.append(
                    (
                        chunk,
                        {
                            "source": filename,
                            "page": page_number,
                            "chunk_index": chunk_index,
                        },
                    )
                )
                chunk_index += 1

        total_chunks = len(results)
        for _, metadata in results:
            metadata["total_chunks"] = total_chunks
        return results

    @staticmethod
    def chunk_with_metadata(
        text: str,
        filename: str,
        chunk_size_tokens: int = None,
        overlap_tokens: int = None,
    ) -> List[Tuple[str, dict]]:
        """Backward-compatible single-page wrapper around :meth:`chunk_pages`."""
        return TokenChunker.chunk_pages(
            [(1, text)], filename, chunk_size_tokens, overlap_tokens
        )
