"""Extract and measure an uploaded project archive.

Three things this module refuses to do:

* **Write outside the extraction directory.** ``ZipFile.extractall`` trusts
  member names, so an archive containing ``../../.bashrc`` or an absolute path
  escapes the temp directory entirely. That is Zip Slip, and it matters as soon
  as anyone else can supply the zip. Members are validated and streamed out
  here instead of delegated.
* **Eat the process.** Archives are capped by member count and uncompressed
  size, because a zip bomb is otherwise just a regular upload.
* **Re-read the same archive on every rerun.** Extraction and file reads are
  cached: the project workspace used to unzip and read every file again on each
  keystroke, which is what made that page feel stuck on anything real.
"""

from __future__ import annotations

import io
import os
import re
import shutil
import tempfile
import zipfile
from collections import Counter

import streamlit as st

IGNORE_FOLDERS = {
    "__pycache__",
    ".git",
    ".venv",
    "venv",
    "node_modules",
    ".idea",
    ".vscode",
}

SOURCE_EXTENSIONS = {
    ".py", ".java", ".js", ".ts", ".c", ".cpp", ".h", ".hpp",
    ".html", ".css", ".sql", ".json", ".md", ".txt",
}

# ── Limits ───────────────────────────────────────────────────
MAX_MEMBERS = 4000
MAX_TOTAL_BYTES = 120 * 1024 * 1024      # uncompressed, all members
MAX_MEMBER_BYTES = 20 * 1024 * 1024      # a single file inside the archive

# ── Prompt budget ────────────────────────────────────────────
MAX_FILE_CHARS = 40_000
MAX_TOTAL_CHARS = 120_000


# ─────────────────────────────────────────────────────────────
#  Extraction
# ─────────────────────────────────────────────────────────────

def _members(archive: zipfile.ZipFile):
    """Yield usable members, rejecting anything that escapes the target."""
    seen = 0
    total = 0
    for info in archive.infolist():
        if info.is_dir():
            continue
        seen += 1
        if seen > MAX_MEMBERS:
            raise ValueError(
                f"The archive has more than {MAX_MEMBERS:,} files. "
                "Upload the project without build output or dependencies."
            )

        name = info.filename.replace("\\", "/")
        if name.startswith("/") or re.match(r"^[A-Za-z]:", name):
            raise ValueError(
                f"The archive contains an absolute path: {info.filename}"
            )

        parts = [part for part in name.split("/") if part not in ("", ".")]
        if any(part == ".." for part in parts):
            raise ValueError(
                f"The archive contains an unsafe path: {info.filename}"
            )
        if not parts:
            continue

        # Symlinks are never extracted: a link is not content, and following
        # one can write outside the sandbox.
        if (info.external_attr >> 16) & 0o170000 == 0o120000:
            continue

        if info.file_size > MAX_MEMBER_BYTES:
            continue
        total += info.file_size
        if total > MAX_TOTAL_BYTES:
            raise ValueError(
                "The archive is larger than "
                f"{MAX_TOTAL_BYTES // (1024 * 1024)} MB uncompressed. "
                "Upload a smaller project."
            )

        yield info, parts


def _extract_bytes(archive_bytes: bytes, archive_name: str) -> str:
    root = tempfile.mkdtemp(prefix="omnix-project-")
    extract_path = os.path.join(root, "project")
    os.makedirs(extract_path, exist_ok=True)

    try:
        with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
            for info, parts in _members(archive):
                target = os.path.join(extract_path, *parts)
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with archive.open(info) as source, open(target, "wb") as sink:
                    shutil.copyfileobj(source, sink, length=1024 * 256)
    except Exception:
        shutil.rmtree(root, ignore_errors=True)
        raise

    return extract_path


@st.cache_resource(show_spinner=False, max_entries=3)
def _extract_cached(archive_bytes: bytes, archive_name: str) -> str:
    return _extract_bytes(archive_bytes, archive_name)


def _archive_bytes(uploaded_zip) -> bytes:
    if hasattr(uploaded_zip, "getvalue"):
        return uploaded_zip.getvalue()
    uploaded_zip.seek(0)
    return uploaded_zip.read()


def extract_project(uploaded_zip):
    """Extract an uploaded zip and return the directory it was unpacked into."""
    return _extract_cached(_archive_bytes(uploaded_zip), uploaded_zip.name)


# ─────────────────────────────────────────────────────────────
#  Structure
# ─────────────────────────────────────────────────────────────

@st.cache_data(show_spinner=False, max_entries=3)
def build_project_tree(project_path):
    lines = []

    for root, dirs, files in os.walk(project_path):
        dirs[:] = sorted(d for d in dirs if d not in IGNORE_FOLDERS)

        level = root.replace(project_path, "").count(os.sep)
        indent = "    " * level

        lines.append(f"{indent}{os.path.basename(root)}/")

        sub_indent = "    " * (level + 1)
        for file in sorted(files):
            lines.append(f"{sub_indent}{file}")

    return "\n".join(lines)


@st.cache_data(show_spinner=False, max_entries=3)
def read_project_files(project_path):
    """Read source files into one prompt-sized blob.

    Bounded twice: per file and overall. The size of the archive no longer
    determines the size of the request, which is what used to produce a
    provider error instead of an answer.
    """
    chunks = []
    used = 0
    truncated = False

    for root, dirs, files in os.walk(project_path):
        dirs[:] = sorted(d for d in dirs if d not in IGNORE_FOLDERS)

        for file in sorted(files):
            extension = os.path.splitext(file)[1].lower()
            if extension not in SOURCE_EXTENSIONS:
                continue

            path = os.path.join(root, file)
            content = _read_text(path)
            if content is None:
                continue

            if len(content) > MAX_FILE_CHARS:
                content = content[:MAX_FILE_CHARS] + "\n[... file truncated ...]"
                truncated = True

            relative_path = os.path.relpath(path, project_path)
            block = f"""
==========================
FILE:
{relative_path}
==========================

{content}

"""
            if used + len(block) > MAX_TOTAL_CHARS:
                truncated = True
                break

            chunks.append(block)
            used += len(block)

        if truncated:
            break

    if truncated:
        chunks.append(
            "\n[... additional files omitted: the project exceeds the prompt "
            "budget. Ask about a specific area for detail ...]\n"
        )

    return "\n".join(chunks)


# =========================================================
#  Measured project statistics
# =========================================================

LANGUAGE_NAMES = {
    ".py": "Python", ".java": "Java", ".js": "JavaScript",
    ".ts": "TypeScript", ".tsx": "TypeScript", ".jsx": "JavaScript",
    ".c": "C", ".cpp": "C++", ".h": "C/C++ header", ".hpp": "C++ header",
    ".html": "HTML", ".css": "CSS", ".sql": "SQL",
    ".json": "JSON", ".md": "Markdown", ".txt": "Text",
}

_DEF_PATTERN = re.compile(
    r"^\s*(?:"
    r"def\s+\w+|"
    r"(?:async\s+)?function\s*\w*\s*\(|"
    r"(?:export\s+)?(?:const|let|var)\s+\w+\s*=\s*(?:async\s*)?\(.*\)\s*=>|"
    r"(?:public|private|protected|static|final|\s)*[\w<>\[\],\s]+\s+\w+\s*\([^;]*\)\s*\{"
    r")",
    re.MULTILINE,
)
_CLASS_PATTERN = re.compile(
    r"^\s*(?:export\s+)?(?:abstract\s+)?(?:class|interface|struct)\s+\w+",
    re.MULTILINE,
)

STACK_MARKERS = {
    "requirements.txt": "Python",
    "pyproject.toml": "Python",
    "Pipfile": "Python",
    "package.json": "Node.js",
    "tsconfig.json": "TypeScript",
    "pom.xml": "Maven",
    "build.gradle": "Gradle",
    "Dockerfile": "Docker",
    "docker-compose.yml": "Docker Compose",
    "Makefile": "Make",
    ".github": "GitHub Actions",
    "Cargo.toml": "Rust",
    "go.mod": "Go",
}

NOTABLE_LIBS = [
    "streamlit", "flask", "django", "fastapi", "react", "vue", "next",
    "express", "pandas", "numpy", "torch", "tensorflow", "langchain",
    "faiss", "sqlalchemy", "pytest", "firebase", "openai", "transformers",
]


@st.cache_data(show_spinner=False, max_entries=3)
def summarize_project(project_path):
    stats = {
        "files": 0,
        "lines": 0,
        "code_lines": 0,
        "definitions": 0,
        "classes": 0,
        "bytes": 0,
        "languages": Counter(),
        "largest": ("", 0),
        "stack": [],
    }

    found_markers = []
    manifest_text = ""

    for root, dirs, files in os.walk(project_path):
        dirs[:] = [d for d in dirs if d not in IGNORE_FOLDERS]

        for directory in dirs:
            if directory in STACK_MARKERS:
                found_markers.append(STACK_MARKERS[directory])

        for name in files:
            if name in STACK_MARKERS:
                found_markers.append(STACK_MARKERS[name])

            extension = os.path.splitext(name)[1].lower()
            if extension not in SOURCE_EXTENSIONS:
                continue

            path = os.path.join(root, name)
            content = _read_text(path)
            if content is None:
                continue

            lines = content.splitlines()
            stats["files"] += 1
            stats["lines"] += len(lines)
            stats["code_lines"] += sum(
                1 for line in lines
                if line.strip() and not line.lstrip().startswith(("#", "//", "*", "/*"))
            )
            stats["bytes"] += len(content.encode("utf-8", "ignore"))
            stats["languages"][LANGUAGE_NAMES.get(extension, extension)] += 1

            if extension not in {".json", ".md", ".txt", ".css"}:
                stats["definitions"] += len(_DEF_PATTERN.findall(content))
                stats["classes"] += len(_CLASS_PATTERN.findall(content))

            if len(lines) > stats["largest"][1]:
                stats["largest"] = (os.path.relpath(path, project_path), len(lines))

            if name in {"requirements.txt", "package.json", "pyproject.toml"}:
                manifest_text += content.lower()

    libs = [lib.title() for lib in NOTABLE_LIBS if lib in manifest_text]
    stats["stack"] = list(dict.fromkeys(found_markers + libs))
    stats["avg_file_lines"] = (
        round(stats["lines"] / stats["files"]) if stats["files"] else 0
    )
    stats["comment_ratio"] = (
        round(100 * (1 - stats["code_lines"] / stats["lines"]))
        if stats["lines"] else 0
    )
    return stats


def _read_text(path):
    """Read a source file, or return None if it isn't readable text."""
    try:
        if os.path.getsize(path) > 5 * 1024 * 1024:
            return None
    except OSError:
        return None

    for encoding in ("utf-8", "latin-1"):
        try:
            with open(path, "r", encoding=encoding) as handle:
                return handle.read()
        except (UnicodeDecodeError, LookupError):
            continue
        except OSError:
            return None
    return None


def build_project_review_prompt(project_tree, project_files, user_prompt):
    return f"""
You are a Senior Software Engineer performing a professional code review.

PROJECT STRUCTURE

{project_tree}


PROJECT FILES

{project_files}


USER REQUEST

{user_prompt}


Review the project and provide:

1. Overall project summary.

2. Strengths.

3. Code smells.

4. Bugs.

5. Possible runtime errors.

6. Security issues.

7. Performance improvements.

8. Folder organization improvements.

9. Missing best practices.

10. Overall project score out of 10.

Be specific. If the source above was truncated, say which conclusions are
limited by that rather than guessing.
"""
