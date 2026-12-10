import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from context import build_messages, build_system_prompt, load_pdf_text, load_text_file


class ContextTests(unittest.TestCase):
    def test_load_text_file_reads_utf8(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            profile_path = Path(temporary_directory) / "summary.txt"
            profile_path.write_text("Márton works with software.", encoding="utf-8")

            self.assertEqual(
                load_text_file(profile_path),
                "Márton works with software.",
            )

    def test_load_text_file_reports_missing_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            missing_path = Path(temporary_directory) / "missing-summary.txt"

            with self.assertRaises(FileNotFoundError):
                load_text_file(missing_path)

    def test_load_pdf_text_joins_readable_pages(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            pdf_path = Path(temporary_directory) / "profile.pdf"
            pdf_path.write_bytes(b"test PDF placeholder")
            reader = SimpleNamespace(
                pages=[
                    SimpleNamespace(extract_text=lambda: "First page."),
                    SimpleNamespace(extract_text=lambda: None),
                    SimpleNamespace(extract_text=lambda: "Second page."),
                ]
            )

            with patch("context.PdfReader", return_value=reader):
                result = load_pdf_text(pdf_path)

            self.assertEqual(result, "First page.\nSecond page.")

    def test_load_pdf_text_reports_missing_file(self) -> None:
        missing_path = Path(tempfile.gettempdir()) / "missing-twin-profile.pdf"

        with self.assertRaises(FileNotFoundError):
            load_pdf_text(missing_path)

    def test_load_pdf_text_reports_unreadable_text(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            pdf_path = Path(temporary_directory) / "profile.pdf"
            pdf_path.write_bytes(b"test PDF placeholder")
            reader = SimpleNamespace(
                pages=[SimpleNamespace(extract_text=lambda: None)]
            )

            with patch("context.PdfReader", return_value=reader):
                with self.assertRaises(ValueError):
                    load_pdf_text(pdf_path)

    def test_build_system_prompt_rejects_empty_profile(self) -> None:
        with self.assertRaises(ValueError):
            build_system_prompt("  ")

    def test_build_system_prompt_sets_identity_grounding_and_languages(self) -> None:
        prompt = build_system_prompt("React and Next.js project experience.")

        self.assertIn("Albert's AI Digital Twin", prompt)
        self.assertIn("Do not invent qualifications", prompt)
        self.assertIn("English, German, Hungarian, or Serbian", prompt)
        self.assertIn("React and Next.js project experience.", prompt)

    def test_unknown_question_logging_is_disabled_by_default(self) -> None:
        prompt = build_system_prompt("A fictional profile without consulting rates.")

        self.assertIn("question logging is disabled", prompt)
        self.assertNotIn("first call record_unknown_question", prompt)

    def test_enabled_features_are_explained_in_prompt(self) -> None:
        prompt = build_system_prompt(
            "A fictional profile.",
            enable_contact_capture=True,
            enable_unknown_question_logging=True,
        )

        self.assertIn("transmitted to the", prompt)
        self.assertIn("first call record_unknown_question", prompt)
        self.assertIn("do not promise follow-up", prompt.lower())

    def test_build_messages_preserves_conversation_order(self) -> None:
        history = [
            {"role": "user", "content": "Hello."},
            {"role": "assistant", "content": "How can I help?"},
        ]

        messages = build_messages("System prompt.", history, "Tell me about projects.")

        self.assertEqual(
            messages,
            [
                {"role": "system", "content": "System prompt."},
                *history,
                {"role": "user", "content": "Tell me about projects."},
            ],
        )
        self.assertEqual(len(history), 2)


if __name__ == "__main__":
    unittest.main()
