"""Regression tests for the behaviour fixed in the audit.

Run with:

    python -m unittest discover -s tests -v

Every test is offline and dependency-light: nothing here calls a model, a
search engine, or Firebase.
"""

from __future__ import annotations

import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import zipfile
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from features import attachment_manager
from features import code_assistant
from storage import database
from storage import db_local
from core import llm_manager
from chat import memory_extractor
from features import pdf_chat
from features import project_analyzer
from core import request_manager
from core import router
from auth import auth


# ─────────────────────────────────────────────────────────────
#  Firebase authentication
# ─────────────────────────────────────────────────────────────

class FirebaseAuthenticationTests(unittest.TestCase):
    def test_password_validation_requires_length_and_special_character(self):
        self.assertFalse(auth._valid_password("password"))
        self.assertFalse(auth._valid_password("Abc123"))
        self.assertTrue(auth._valid_password("Abc123!!"))

    def test_password_reset_error_uses_friendly_message(self):
        fake_response = type(
            "FakeResponse",
            (),
            {
                "ok": False,
                "json": lambda self: {
                    "error": {"message": "EMAIL_NOT_FOUND"}
                },
            },
        )()
        self.assertEqual(
            auth._firebase_error(fake_response),
            "No account was found for this email.",
        )


# ─────────────────────────────────────────────────────────────
#  Firebase credentials
# ─────────────────────────────────────────────────────────────

class FirebaseServiceAccountTests(unittest.TestCase):
    def test_loads_service_account_from_environment_json(self):
        account = {"type": "service_account", "project_id": "test-project"}
        fake_streamlit = type("FakeStreamlit", (), {"secrets": {}})()

        with patch.object(database, "FIREBASE_SERVICE_ACCOUNT_JSON", json.dumps(account)):
            self.assertEqual(database._firebase_service_account(fake_streamlit), account)

    def test_rejects_malformed_environment_json(self):
        fake_streamlit = type("FakeStreamlit", (), {"secrets": {}})()

        with patch.object(database, "FIREBASE_SERVICE_ACCOUNT_JSON", "{not-json"):
            with self.assertRaisesRegex(RuntimeError, "must contain valid JSON"):
                database._firebase_service_account(fake_streamlit)

    def test_prefers_secrets_file_service_account(self):
        account = {"type": "service_account", "project_id": "file-project"}
        fake_streamlit = type(
            "FakeStreamlit", (), {"secrets": {"firebase": account}}
        )()

        with patch.object(database, "FIREBASE_SERVICE_ACCOUNT_JSON", "{not-json"):
            self.assertEqual(database._firebase_service_account(fake_streamlit), account)


# ─────────────────────────────────────────────────────────────
#  Provider fallback
# ─────────────────────────────────────────────────────────────

class ProviderFallbackTests(unittest.TestCase):
    def test_auto_tries_only_gemini_and_groq(self):
        attempted = []

        def unavailable(name):
            def call(*_args):
                attempted.append(name)
                raise llm_manager.ProviderUnavailable("offline")

            return call

        providers = {
            "Gemini": unavailable("Gemini"),
            "Groq": unavailable("Groq"),
            "Unexpected": unavailable("Unexpected"),
        }
        with patch.dict(llm_manager.PROVIDERS, providers, clear=True):
            result = llm_manager.generate_response("Auto", "test")

        self.assertEqual(attempted, ["Gemini", "Groq"])
        self.assertEqual(result["provider"], "None")
        self.assertEqual(set(result["errors"]), {"Gemini", "Groq"})


# ─────────────────────────────────────────────────────────────
#  Router
# ─────────────────────────────────────────────────────────────

class RouterTests(unittest.TestCase):
    def test_ordinary_words_do_not_trigger_search(self):
        for prompt in (
            "explain the result of a join",
            "how do I get the current value of a variable",
            "what does this function return",
        ):
            self.assertEqual(router.detect_task(prompt), "chat", prompt)

    def test_live_questions_go_to_search(self):
        for prompt in ("what is the latest news", "gold price right now"):
            self.assertEqual(router.detect_task(prompt), "web", prompt)

    def test_explicit_search_wins(self):
        self.assertEqual(router.detect_task("search the web for pytest fixtures"), "web")

    def test_authoring_opener_stays_in_chat(self):
        self.assertEqual(router.detect_task("write a function that prints today's date"), "chat")

    def test_attachment_overrides_wording(self):
        self.assertEqual(router.detect_task("latest news", has_pdf=True), "pdf")
        self.assertEqual(router.detect_task("describe it", has_image=True), "vision")


# ─────────────────────────────────────────────────────────────
#  Code task detection
# ─────────────────────────────────────────────────────────────

class CodeTaskTests(unittest.TestCase):
    def test_no_substring_false_positives(self):
        # "latest" contains "test" and "prefix" contains "fix".
        self.assertEqual(code_assistant.detect_code_task("what changes in the latest release"), "generate")
        self.assertEqual(code_assistant.detect_code_task("prefix the path with a slash"), "generate")

    def test_real_tasks_detected(self):
        cases = {
            "fix this bug": "debug",
            "there is an exception in the parser": "debug",
            "make it faster": "optimize",
            "add unit tests": "test",
            "clean up this function": "refactor",
            "explain how this loop works": "explain",
        }
        for prompt, expected in cases.items():
            self.assertEqual(code_assistant.detect_code_task(prompt), expected, prompt)

    def test_explain_opener_beats_debug_words(self):
        self.assertEqual(code_assistant.detect_code_task("Explain this error message"), "explain")


# ─────────────────────────────────────────────────────────────
#  Memory
# ─────────────────────────────────────────────────────────────

class MemoryTests(unittest.TestCase):
    def test_name_capture_stops_at_clause(self):
        facts = memory_extractor.extract_memory(
            "my name is Ravi and I want to become a data scientist"
        )
        self.assertEqual(facts.get("name"), "Ravi")
        self.assertEqual(facts.get("goal"), "data scientist")

    def test_empty_and_filler_are_ignored(self):
        self.assertEqual(memory_extractor.extract_memory(""), {})
        self.assertNotIn("name", memory_extractor.extract_memory("my name is the"))


# ─────────────────────────────────────────────────────────────
#  Local storage
# ─────────────────────────────────────────────────────────────

class LocalStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        db_local.DB_PATH = os.path.join(self.tmp, "test.db")
        db_local._conn = None

    def tearDown(self):
        if db_local._conn is not None:
            db_local._conn.close()
            db_local._conn = None
        db_local.DB_PATH = os.path.join(ROOT, "omnix_local.db")
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_chat_roundtrip_and_pin(self):
        db_local.save_chat("u1", "c1", "First")
        db_local.save_message("u1", "c1", "user", "hello")
        db_local.pin_chat("u1", "c1", True)

        chats = db_local.load_chat("u1")
        self.assertEqual(chats[0]["id"], "c1")
        self.assertTrue(chats[0]["pinned"])
        self.assertEqual(db_local.load_messages("u1", "c1")[0]["content"], "hello")

    def test_messages_are_scoped_to_owner(self):
        db_local.save_chat("u1", "c1", "First")
        db_local.save_message("u1", "c1", "user", "secret")
        self.assertEqual(db_local.load_messages("u2", "c1"), [])

        db_local.delete_chat("u2", "c1")            # wrong owner: no-op
        self.assertEqual(len(db_local.load_messages("u1", "c1")), 1)

        db_local.delete_chat("u1", "c1")
        self.assertEqual(db_local.load_messages("u1", "c1"), [])

    def test_replace_last_assistant_only_touches_owner(self):
        db_local.save_chat("u1", "c1", "First")
        db_local.save_message("u1", "c1", "user", "hi")
        db_local.save_message("u1", "c1", "assistant", "old")

        self.assertFalse(db_local.replace_last_assistant_message("u2", "c1", "hacked"))
        self.assertTrue(db_local.replace_last_assistant_message("u1", "c1", "new"))
        self.assertEqual(db_local.load_messages("u1", "c1")[-1]["content"], "new")

    def test_memory_roundtrip(self):
        db_local.save_memory("u1", "name", "Ravi")
        db_local.save_memory("u1", "name", "Ravi K")
        self.assertEqual(db_local.load_memory("u1"), {"name": "Ravi K"})
        db_local.delete_memory_key("u1", "name")
        self.assertEqual(db_local.load_memory("u1"), {})


# ─────────────────────────────────────────────────────────────
#  PDF retrieval
# ─────────────────────────────────────────────────────────────

class PdfRetrievalTests(unittest.TestCase):
    def test_chunks_respect_size_and_overlap(self):
        text = "\n\n".join(f"Paragraph {i}. " + ("word " * 200) for i in range(6))
        chunks = pdf_chat.get_chunks(text)
        self.assertTrue(chunks)
        self.assertTrue(all(len(chunk) <= pdf_chat.CHUNK_SIZE + 5 for chunk in chunks))

    def test_empty_text_produces_no_chunks(self):
        self.assertEqual(pdf_chat.get_chunks("   "), [])

    def test_lexical_search_ranks_the_matching_chunk_first(self):
        store = pdf_chat.LexicalStore(
            [
                "The invoice total is payable within thirty days.",
                "Photosynthesis converts light into chemical energy.",
                "Shipping is handled by the warehouse team.",
            ]
        )
        hits = store.similarity_search("how long do I have to pay the invoice", k=1)
        self.assertEqual(hits[0].page_content, store.documents[0].page_content)

    def test_empty_query_returns_documents(self):
        store = pdf_chat.LexicalStore(["alpha", "beta"])
        self.assertEqual(len(store.similarity_search("", k=2)), 2)


# ─────────────────────────────────────────────────────────────
#  Project archives
# ─────────────────────────────────────────────────────────────

class _FakeUpload:
    def __init__(self, name: str, data: bytes) -> None:
        self.name = name
        self._data = data

    def getvalue(self) -> bytes:
        return self._data

    def seek(self, _position: int) -> None:
        return None

    def read(self) -> bytes:
        return self._data


def _zip_bytes(entries: dict[str, str]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, content in entries.items():
            archive.writestr(name, content)
    return buffer.getvalue()


class ProjectArchiveTests(unittest.TestCase):
    def test_zip_slip_is_rejected(self):
        payload = _zip_bytes({"../escape.txt": "nope"})
        with self.assertRaises(ValueError):
            project_analyzer.extract_project(_FakeUpload("evil.zip", payload))

    def test_absolute_path_is_rejected(self):
        payload = _zip_bytes({"/etc/passwd": "nope"})
        with self.assertRaises(ValueError):
            project_analyzer.extract_project(_FakeUpload("evil.zip", payload))

    def test_regular_archive_extracts_and_measures(self):
        payload = _zip_bytes(
            {
                "app.py": "def main():\n    return 1\n",
                "requirements.txt": "streamlit\n",
                "nested/util.js": "export function add(a, b) { return a + b; }\n",
                "nested/notes.txt": "hello",
            }
        )
        path = project_analyzer.extract_project(_FakeUpload("ok.zip", payload))

        self.assertTrue(os.path.exists(os.path.join(path, "app.py")))
        self.assertTrue(os.path.exists(os.path.join(path, "nested", "util.js")))

        tree = project_analyzer.build_project_tree(path)
        self.assertIn("nested/", tree)
        self.assertIn("app.py", tree)

        stats = project_analyzer.summarize_project(path)
        self.assertEqual(stats["files"], 4)
        self.assertIn("Python", stats["stack"])
        self.assertIn("Python", stats["languages"])

        contents = project_analyzer.read_project_files(path)
        self.assertIn("def main", contents)
        self.assertLessEqual(len(contents), project_analyzer.MAX_TOTAL_CHARS + 400)

    def test_prompt_budget_is_enforced(self):
        big = "x = 1\n" * 40_000       # 240k characters in one file
        payload = _zip_bytes({"big.py": big})
        path = project_analyzer.extract_project(_FakeUpload("big.zip", payload))

        contents = project_analyzer.read_project_files(path)
        self.assertLessEqual(len(contents), project_analyzer.MAX_TOTAL_CHARS + 400)
        self.assertIn("truncated", contents)


# ─────────────────────────────────────────────────────────────
#  Attachments and prompt assembly
# ─────────────────────────────────────────────────────────────

class PromptTests(unittest.TestCase):
    def test_text_attachment_is_classified(self):
        self.assertEqual(
            attachment_manager.detect_attachment_type(_FakeUpload("notes.md", b"x")),
            "text",
        )
        self.assertEqual(
            attachment_manager.detect_attachment_type(_FakeUpload("photo.webp", b"x")),
            "image",
        )

    def test_long_file_reads_are_capped(self):
        payload = b"a" * (attachment_manager.MAX_TEXT_CHARS + 500)
        text = attachment_manager.read_code_file(_FakeUpload("big.py", payload))
        self.assertIn("truncated", text)
        self.assertLessEqual(
            len(text), attachment_manager.MAX_TEXT_CHARS + len(attachment_manager.TRUNCATION_NOTE)
        )

    def test_text_prompt_includes_document(self):
        prompt = request_manager.build_text_query(
            "summarise this", _FakeUpload("notes.md", b"line one\nline two")
        )
        self.assertIn("line one", prompt)
        self.assertIn("summarise this", prompt)
        self.assertIn("notes.md", prompt)

    def test_plain_prompt_passes_through(self):
        self.assertEqual(
            request_manager.build_query("hello", "chat", None, None, None, None),
            "hello",
        )


# ─────────────────────────────────────────────────────────────
#  PDF pipeline, end to end
# ─────────────────────────────────────────────────────────────

def _minimal_pdf(lines: list[str]) -> bytes:
    """A one-page PDF with real text, built without a PDF library."""
    content = "BT /F1 14 Tf 72 720 Td " + " ".join(
        f"({line}) Tj 0 -20 Td" for line in lines
    ) + " ET"
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        "/Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(content)} >>\nstream\n{content}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n{body}\nendobj\n".encode()

    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n".encode()
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref}\n%%EOF\n"
    ).encode()
    return bytes(out)


class _FakeSessionState(dict):
    def get(self, key, default=None):
        return super().get(key, default)


class PdfPromptTests(unittest.TestCase):
    def setUp(self):
        self.pdf = _FakeUpload(
            "invoice.pdf",
            _minimal_pdf(
                [
                    "Invoice 4021: total due 1450 USD payable in 30 days.",
                    "Photosynthesis converts light into chemical energy.",
                ]
            ),
        )

    def test_text_is_extracted_from_the_document(self):
        text = pdf_chat.get_pdf_text(self.pdf)
        self.assertIn("1450 USD", text)

    def test_relevant_chunk_wins_and_reaches_the_prompt(self):
        text = pdf_chat.get_pdf_text(self.pdf)
        store = pdf_chat.LexicalStore(pdf_chat.get_chunks(text))

        original = request_manager.st
        try:
            request_manager.st = type(
                "FakeSt", (), {"session_state": {"vector_store": store}}
            )
            prompt = request_manager.build_pdf_query(
                "When is the invoice payable?", self.pdf
            )
        finally:
            request_manager.st = original

        self.assertIn("1450 USD", prompt)
        self.assertIn("When is the invoice payable?", prompt)

    def test_missing_index_explains_why(self):
        original = request_manager.st
        try:
            request_manager.st = type("FakeSt", (), {"session_state": {}})
            prompt = request_manager.build_pdf_query("Summarise this", self.pdf)
        finally:
            request_manager.st = original

        self.assertIn("No readable text", prompt)


if __name__ == "__main__":
    unittest.main()
