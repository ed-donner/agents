import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from tools import (
    execute_tool_call,
    get_enabled_tools,
    record_contact_request,
    record_unknown_question,
)


class ToolTests(unittest.TestCase):
    ENABLED_NAMES = {
        "record_contact_request",
        "record_unknown_question",
    }

    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.data_dir = Path(self.temporary_directory.name)
        patcher = patch("tools.DATA_DIR", self.data_dir)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_records_contact_and_unknown_question_with_utc_timestamps(self) -> None:
        record_contact_request("Test Visitor", "visitor@example.test", True, "Hello")
        record_contact_request("Second Visitor", "second@example.test", True)
        record_unknown_question("Which frontend framework was used?")

        contacts = json.loads((self.data_dir / "contact_requests.json").read_text(encoding="utf-8"))
        questions = json.loads((self.data_dir / "unknown_questions.json").read_text(encoding="utf-8"))
        self.assertEqual(len(contacts), 2)
        self.assertEqual(contacts[0]["email"], "visitor@example.test")
        self.assertTrue(contacts[0]["consent"])
        self.assertEqual(questions[0]["question"], "Which frontend framework was used?")
        for record in [contacts[0], questions[0]]:
            timestamp = datetime.fromisoformat(record["timestamp_utc"])
            self.assertEqual(timestamp.utcoffset().total_seconds(), 0)

    def test_missing_consent_and_invalid_email_do_not_create_file(self) -> None:
        with self.assertRaises(ValueError):
            record_contact_request("Test Visitor", "visitor@example.test", False)
        with self.assertRaises(ValueError):
            record_contact_request("Test Visitor", "not-an-email", True)
        self.assertFalse((self.data_dir / "contact_requests.json").exists())

    def test_contact_tool_requires_actual_visitor_checkbox_consent(self) -> None:
        args = json.dumps(
            {"name": "Test Visitor", "email": "visitor@example.test", "consent": True}
        )
        result = execute_tool_call(
            "record_contact_request", args, False, self.ENABLED_NAMES
        )

        self.assertFalse(result["ok"])
        self.assertFalse((self.data_dir / "contact_requests.json").exists())

    def test_unknown_question_rejects_obvious_contact_details(self) -> None:
        with self.assertRaises(ValueError):
            record_unknown_question("Email visitor@example.test about the project")
        self.assertFalse((self.data_dir / "unknown_questions.json").exists())

    def test_corrupted_json_is_not_overwritten(self) -> None:
        file_path = self.data_dir / "contact_requests.json"
        file_path.write_text("{corrupted", encoding="utf-8")

        result = execute_tool_call(
            "record_contact_request",
            json.dumps({"name": "Test Visitor", "email": "visitor@example.test", "consent": True}),
            True,
            self.ENABLED_NAMES,
        )

        self.assertFalse(result["ok"])
        self.assertIn("Invalid JSON", result["error"])
        self.assertEqual(file_path.read_text(encoding="utf-8"), "{corrupted")

    def test_write_failure_preserves_existing_records(self) -> None:
        file_path = self.data_dir / "unknown_questions.json"
        original = '[{"question": "Existing question"}]'
        file_path.write_text(original, encoding="utf-8")

        with patch("tools.os.replace", side_effect=OSError("write failed")):
            result = execute_tool_call(
                "record_unknown_question",
                '{"question": "New question"}',
                False,
                self.ENABLED_NAMES,
            )

        self.assertFalse(result["ok"])
        self.assertEqual(file_path.read_text(encoding="utf-8"), original)
        self.assertEqual(list(self.data_dir.iterdir()), [file_path])

    def test_unknown_tool_and_malformed_arguments_are_rejected(self) -> None:
        self.assertFalse(
            execute_tool_call("not_allowed", "{}", True, self.ENABLED_NAMES)["ok"]
        )
        self.assertFalse(
            execute_tool_call(
                "record_unknown_question", "{", True, self.ENABLED_NAMES
            )["ok"]
        )
        self.assertFalse(
            execute_tool_call(
                "record_unknown_question", "[]", True, self.ENABLED_NAMES
            )["ok"]
        )
        self.assertFalse(
            execute_tool_call(
                "record_unknown_question", "{}", True, self.ENABLED_NAMES
            )["ok"]
        )
        self.assertEqual(list(self.data_dir.iterdir()), [])

    def test_tool_schemas_are_enabled_independently(self) -> None:
        self.assertEqual(get_enabled_tools(False, False), [])
        self.assertEqual(
            [
                item["function"]["name"]
                for item in get_enabled_tools(True, False)
            ],
            ["record_contact_request"],
        )
        self.assertEqual(
            [
                item["function"]["name"]
                for item in get_enabled_tools(False, True)
            ],
            ["record_unknown_question"],
        )

    def test_disabled_tools_cannot_write_records(self) -> None:
        contact = execute_tool_call(
            "record_contact_request",
            json.dumps(
                {
                    "name": "Test Visitor",
                    "email": "visitor@example.test",
                    "consent": True,
                }
            ),
            True,
            set(),
        )
        question = execute_tool_call(
            "record_unknown_question",
            '{"question": "Question not in the profile"}',
            False,
            set(),
        )

        self.assertFalse(contact["ok"])
        self.assertFalse(question["ok"])
        self.assertEqual(list(self.data_dir.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
