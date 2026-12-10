"""PDF text extraction and retrieval.

Retrieval is deliberately dependency-light. The semantic path — sentence
transformers and FAISS — is used only when those optional packages are
installed; otherwise a pure-Python lexical index answers the query. The heavy
stack used to be mandatory, which pulled ~2 GB of torch into the install and
made the app fail to build on Streamlit Community Cloud's 1 GB limit. To opt
into semantic search:

    pip install -r requirements-extras.txt

`pip install pypdf` is all that is strictly required.

The index is cached per document hash, so a rerun, a page turn, or a second
question about the same PDF re-embeds nothing.
"""

from __future__ import annotations

import hashlib
import logging
import math
import re
from collections import Counter
from dataclasses import dataclass

import streamlit as st

logger = logging.getLogger(__name__)

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200


# ─────────────────────────────────────────────────────────────
#  Extraction
# ─────────────────────────────────────────────────────────────

@st.cache_data(show_spinner=False)
def _pages_from_bytes(pdf_bytes: bytes) -> list[str]:
    """Extract one string per PDF page.

    Cached on the file's bytes, so paging through a document in the PDF
    workspace re-parses nothing.
    """
    import io

    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(pdf_bytes))
    pages = []
    for page in reader.pages:
        try:
            pages.append((page.extract_text() or "").strip())
        except Exception:
            # A single malformed page shouldn't lose the rest of the document.
            pages.append("")
    return pages


def _read_bytes(uploaded_pdf) -> bytes:
    uploaded_pdf.seek(0)
    return uploaded_pdf.getvalue()


def get_pdf_pages(uploaded_pdf) -> list[str]:
    """Real page boundaries, preserving empty pages so numbering is honest."""
    if uploaded_pdf is None:
        return []
    try:
        pages = _pages_from_bytes(_read_bytes(uploaded_pdf))
    except Exception as exc:
        st.session_state["_pdf_error"] = f"Could not read this PDF: {exc}"
        return []
    st.session_state["_pdf_error"] = ""
    return pages


def get_pdf_text(uploaded_pdf) -> str:
    """The whole document as one string."""
    pages = get_pdf_pages(uploaded_pdf)
    return "\n\n".join(page for page in pages if page).strip()


def pdf_error() -> str:
    """Why the last extraction failed, if it did."""
    return st.session_state.get("_pdf_error", "")


# ─────────────────────────────────────────────────────────────
#  Chunking
# ─────────────────────────────────────────────────────────────

def _split_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """Split on paragraph, then sentence, then character boundaries.

    Deliberately local: `langchain-text-splitters` drags in langchain-core,
    pydantic and langsmith for what is thirty lines of string handling.
    """
    if not text or not text.strip():
        return []

    pieces: list[str] = []
    for paragraph in re.split(r"\n\s*\n", text):
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        if len(paragraph) <= size:
            pieces.append(paragraph)
            continue

        buffer = ""
        for sentence in re.split(r"(?<=[.!?])\s+", paragraph):
            if len(sentence) > size:
                if buffer:
                    pieces.append(buffer)
                    buffer = ""
                step = max(1, size - overlap)
                for start in range(0, len(sentence), step):
                    pieces.append(sentence[start:start + size])
                continue
            candidate = f"{buffer} {sentence}".strip() if buffer else sentence
            if len(candidate) <= size:
                buffer = candidate
            else:
                pieces.append(buffer)
                buffer = sentence
        if buffer:
            pieces.append(buffer)

    chunks: list[str] = []
    current = ""
    for piece in pieces:
        candidate = f"{current}\n\n{piece}" if current else piece
        if len(candidate) <= size:
            current = candidate
            continue

        if current:
            chunks.append(current)
        tail = current[-overlap:] if current else ""
        current = f"{tail}\n\n{piece}".strip() if tail else piece

        # A single piece can still exceed the window (a long table row).
        while len(current) > size:
            chunks.append(current[:size])
            current = current[size - overlap:] if overlap else current[size:]

    if current.strip():
        chunks.append(current)

    return [chunk.strip() for chunk in chunks if chunk.strip()]


def get_chunks(text: str) -> list[str]:
    return _split_text(text)


# ─────────────────────────────────────────────────────────────
#  Lexical retrieval (no optional dependencies)
# ─────────────────────────────────────────────────────────────

@dataclass
class _Document:
    """Same shape as a LangChain `Document`, which is all we consume."""

    page_content: str


_TOKEN_RE = re.compile(r"[a-z0-9]+")

_STOPWORDS = {
    "the", "and", "for", "are", "but", "not", "you", "all", "any", "can",
    "had", "her", "was", "one", "our", "out", "his", "has", "how", "its",
    "who", "did", "yes", "this", "that", "with", "from", "they", "them",
    "then", "than", "there", "these", "those", "what", "when", "where",
    "which", "while", "will", "would", "could", "should", "about", "into",
    "over", "such", "some", "more", "most", "also", "been", "were", "have",
    "does", "each", "just", "only", "very", "your", "you're", "it's",
}


class LexicalStore:
    """A small TF-IDF index with the FAISS call signature we rely on.

    Used when the optional embedding stack isn't installed. Ranking is
    keyword-based rather than semantic: it will not connect "revenue" to
    "income", but it never downloads a model and never fails to build.
    """

    backend = "keyword search"

    def __init__(self, chunks: list[str]) -> None:
        self.documents = [_Document(chunk) for chunk in chunks]
        self._tokens = [self._tokenize(chunk) for chunk in chunks]
        self._counts = [Counter(tokens) for tokens in self._tokens]
        self._lengths = [max(1, len(tokens)) for tokens in self._tokens]

        document_freq: Counter = Counter()
        for tokens in self._tokens:
            document_freq.update(set(tokens))

        total = max(1, len(self.documents))
        self._idf = {
            term: math.log((total + 1) / (freq + 1)) + 1.0
            for term, freq in document_freq.items()
        }

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        return [
            token
            for token in _TOKEN_RE.findall((text or "").lower())
            if len(token) > 1 and token not in _STOPWORDS
        ]

    def similarity_search(self, query: str, k: int = 4) -> list[_Document]:
        terms = self._tokenize(query or "")
        if not terms or not self.documents:
            return self.documents[:k]

        unique_terms = list(dict.fromkeys(terms))
        scored: list[tuple[float, int]] = []
        for index, counts in enumerate(self._counts):
            score = 0.0
            for term in unique_terms:
                frequency = counts.get(term, 0)
                if not frequency:
                    continue
                # Saturating term frequency keeps a page that repeats one word
                # from outranking a page that actually answers the question.
                weight = frequency / (frequency + 1.5)
                score += self._idf.get(term, 1.0) * weight
            if score:
                scored.append((score / math.sqrt(self._lengths[index]), index))

        scored.sort(key=lambda item: (-item[0], item[1]))
        return [self.documents[index] for _, index in scored[:k]]


# ─────────────────────────────────────────────────────────────
#  Optional semantic retrieval
# ─────────────────────────────────────────────────────────────

@st.cache_resource(show_spinner=False)
def _embeddings():
    """Load the sentence-transformer once per process (optional extras)."""
    from langchain_huggingface import HuggingFaceEmbeddings

    return HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)


def _build_store(chunks: tuple[str, ...]):
    """Semantic index if the extras are installed, lexical index otherwise.

    The fallback is silent on purpose: a missing optional package should
    downgrade retrieval quality, not block a question about a document.
    """
    try:
        from langchain_community.vectorstores import FAISS

        store = FAISS.from_texts(list(chunks), embedding=_embeddings())
        store.backend = "semantic search"
        return store
    except Exception as exc:  # ImportError, model download failure, no memory
        logger.info("Semantic PDF retrieval unavailable (%s); using keywords", exc)
        return LexicalStore(list(chunks))


@st.cache_resource(show_spinner=False, max_entries=6)
def _store_for(pdf_id: str, chunks: tuple[str, ...]):
    """One index per document hash, shared by every rerun in the process."""
    return _build_store(chunks)


def create_vector_store(chunks: list[str]):
    """Kept for older call sites."""
    if not chunks:
        return None
    return _build_store(tuple(chunks))


def process_pdf(uploaded_pdf):
    """Return ``(pdf_id, store)``; the store is None if unusable.

    ``pdf_id`` is a hash of the file contents, so the caller can tell a
    genuinely new upload from a rerun with the same file.
    """
    if uploaded_pdf is None:
        return None, None

    st.session_state["_pdf_error"] = ""

    try:
        pdf_bytes = _read_bytes(uploaded_pdf)
    except Exception as exc:
        st.session_state["_pdf_error"] = f"Could not read the file: {exc}"
        return None, None

    pdf_id = hashlib.md5(pdf_bytes).hexdigest()

    text = get_pdf_text(uploaded_pdf)
    if not text:
        if not st.session_state.get("_pdf_error"):
            st.session_state["_pdf_error"] = (
                "No selectable text found. This PDF is probably a scan and "
                "would need OCR."
            )
        return pdf_id, None

    chunks = tuple(get_chunks(text))
    if not chunks:
        return pdf_id, None

    try:
        return pdf_id, _store_for(pdf_id, chunks)
    except Exception as exc:
        st.session_state["_pdf_error"] = f"Could not build the search index: {exc}"
        return pdf_id, None
