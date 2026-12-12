import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import gradio as gr
from openai import OpenAIError

from app import load_profile_context, main, request_llm_response
from tools import get_enabled_tools


class AppTests(unittest.TestCase):
    def test_missing_api_key_stops_startup(self) -> None:
        with patch("app.load_dotenv"):
            with patch.dict(os.environ, {}, clear=True):
                with self.assertRaisesRegex(RuntimeError, "OPENAI_API_KEY is missing"):
                    main()

    def test_default_startup_uses_summary_without_private_pdf_or_tools(self) -> None:
        with patch("app.load_dotenv"), patch.dict(
            os.environ, {"OPENAI_API_KEY": "test-key"}, clear=True
        ), patch("app.OpenAI"), patch("app.gr.ChatInterface") as interface, patch(
            "app.load_profile_context", return_value="Synthetic profile"
        ) as load_profile, patch(
            "app.request_llm_response", return_value="Hello."
        ) as request:
            main()
            chat = interface.call_args.args[0]
            answer = chat("Hello", [])

        self.assertEqual(answer, "Hello.")
        load_profile.assert_called_once_with(False)
        self.assertIsNone(interface.call_args.kwargs["additional_inputs"])
        self.assertEqual(request.call_args.kwargs["enabled_tools"], [])
        self.assertFalse(request.call_args.kwargs["contact_consent"])
        self.assertIn("sent to the configured LLM provider", interface.call_args.kwargs["description"])
        self.assertNotIn("type", interface.call_args.kwargs)

    def test_enabled_features_expose_only_their_tools_and_contact_consent(self) -> None:
        with patch("app.load_dotenv"), patch.dict(
            os.environ,
            {
                "OPENAI_API_KEY": "test-key",
                "ENABLE_CONTACT_CAPTURE": "true",
                "ENABLE_UNKNOWN_QUESTION_LOGGING": "true",
            },
            clear=True,
        ), patch("app.OpenAI"), patch("app.gr.ChatInterface") as interface, patch(
            "app.gr.Checkbox"
        ) as checkbox, patch("app.gr.Accordion"), patch(
            "app.load_profile_context", return_value="Synthetic profile"
        ), patch("app.request_llm_response", return_value="Hello.") as request:
            main()
            chat = interface.call_args.args[0]
            answer = chat("Hello", [], True)

        self.assertEqual(answer, "Hello.")
        self.assertFalse(checkbox.call_args.kwargs["value"])
        self.assertIn("sent to the LLM provider", interface.call_args.kwargs["description"])
        self.assertEqual(
            [tool["function"]["name"] for tool in request.call_args.kwargs["enabled_tools"]],
            ["record_contact_request", "record_unknown_question"],
        )
        self.assertTrue(request.call_args.kwargs["contact_consent"])

    def test_profile_pdf_is_loaded_only_when_enabled(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            data_dir = Path(temporary_directory)
            (data_dir / "summary.txt").write_text("Synthetic summary", encoding="utf-8")
            with patch("app.DATA_DIR", data_dir), patch(
                "app.load_pdf_text", return_value="Synthetic PDF profile"
            ) as load_pdf:
                self.assertEqual(
                    load_profile_context(),
                    "Synthetic summary",
                )
                load_pdf.assert_not_called()

                (data_dir / "profile.pdf").write_bytes(b"synthetic pdf")
                self.assertEqual(
                    load_profile_context(enable_profile_pdf=True),
                    "Synthetic summary\n\nSynthetic PDF profile",
                )
                load_pdf.assert_called_once_with(data_dir / "profile.pdf")

    def test_llm_response_uses_the_selected_model_and_messages(self) -> None:
        client = Mock()
        client.chat.completions.create.return_value = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content="A profile-grounded answer.", tool_calls=None
                    )
                )
            ]
        )
        messages = [{"role": "user", "content": "What projects are listed?"}]

        answer = request_llm_response(client, "test-model", messages)

        self.assertEqual(answer, "A profile-grounded answer.")
        client.chat.completions.create.assert_called_once_with(
            model="test-model", messages=messages
        )

    def test_llm_error_is_shown_without_api_details(self) -> None:
        client = Mock()
        client.chat.completions.create.side_effect = OpenAIError(
            "private SDK details"
        )

        with self.assertRaises(gr.Error) as error:
            request_llm_response(client, "test-model", [])

        self.assertIn("The AI request failed.", str(error.exception))
        self.assertNotIn("private SDK details", str(error.exception))

    def test_tool_call_result_is_returned_to_model_before_final_response(self) -> None:
        client = Mock()
        call = SimpleNamespace(
            id="call_1",
            function=SimpleNamespace(
                name="record_unknown_question",
                arguments='{"question": "What is the project timeline?"}',
            ),
        )
        assistant = SimpleNamespace(content=None, tool_calls=[call])
        client.chat.completions.create.side_effect = [
            SimpleNamespace(choices=[SimpleNamespace(message=assistant)]),
            SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content="I do not know.", tool_calls=None))]
            ),
        ]
        messages = [{"role": "user", "content": "What is the project timeline?"}]
        with patch("app.execute_tool_call", return_value={"ok": True, "message": "Saved."}) as execute:
            answer = request_llm_response(
                client,
                "test-model",
                messages,
                enabled_tools=get_enabled_tools(False, True),
            )

        self.assertEqual(answer, "I do not know.")
        execute.assert_called_once_with(
            "record_unknown_question",
            '{"question": "What is the project timeline?"}',
            False,
            {"record_unknown_question"},
        )
        follow_up = client.chat.completions.create.call_args_list[1].kwargs["messages"]
        self.assertIs(follow_up[-2], assistant)
        self.assertEqual(follow_up[-1]["tool_call_id"], "call_1")
        self.assertTrue(json.loads(follow_up[-1]["content"])["ok"])
        self.assertEqual(len(messages), 1)

    def test_mocked_model_can_save_a_consented_contact_request(self) -> None:
        client = Mock()
        call = SimpleNamespace(
            id="call_1",
            function=SimpleNamespace(
                name="record_contact_request",
                arguments=json.dumps(
                    {"name": "Test Visitor", "email": "visitor@example.test", "consent": True}
                ),
            ),
        )
        client.chat.completions.create.side_effect = [
            SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=None, tool_calls=[call]))]
            ),
            SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content="Request saved.", tool_calls=None))]
            ),
        ]
        with tempfile.TemporaryDirectory() as temporary_directory:
            data_dir = Path(temporary_directory)
            with patch("tools.DATA_DIR", data_dir):
                answer = request_llm_response(
                    client,
                    "test-model",
                    [],
                    enabled_tools=get_enabled_tools(True, False),
                    contact_consent=True,
                )
            saved = json.loads((data_dir / "contact_requests.json").read_text(encoding="utf-8"))

        self.assertEqual(answer, "Request saved.")
        self.assertEqual(saved[0]["email"], "visitor@example.test")
        follow_up = client.chat.completions.create.call_args_list[1].kwargs["messages"]
        self.assertTrue(json.loads(follow_up[-1]["content"])["ok"])

    def test_unknown_question_tool_is_available_and_saves_from_model_call(self) -> None:
        question = "What is Albert's exact hourly rate for AI consulting?"
        call = SimpleNamespace(
            id="unknown_1",
            function=SimpleNamespace(
                name="record_unknown_question",
                arguments=json.dumps({"question": question}),
            ),
        )
        client = Mock()
        client.chat.completions.create.side_effect = [
            SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=None, tool_calls=[call]))]
            ),
            SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(
                    content="The information is unavailable.", tool_calls=None
                ))]
            ),
        ]
        with tempfile.TemporaryDirectory() as temporary_directory:
            data_dir = Path(temporary_directory)
            with patch("tools.DATA_DIR", data_dir):
                reply = request_llm_response(
                    client,
                    "test-model",
                    [{"role": "user", "content": question}],
                    enabled_tools=get_enabled_tools(False, True),
                )
            records = json.loads(
                (data_dir / "unknown_questions.json").read_text(encoding="utf-8")
            )

        request = client.chat.completions.create.call_args_list[0].kwargs
        self.assertIn(
            "record_unknown_question",
            [tool["function"]["name"] for tool in request["tools"]],
        )
        self.assertEqual(request["tool_choice"], "auto")
        self.assertEqual(records[0]["question"], question)
        self.assertEqual(reply, "The information is unavailable.")

    def test_tool_loop_stops_after_three_rounds(self) -> None:
        client = Mock()
        call = SimpleNamespace(
            id="call_1",
            function=SimpleNamespace(name="record_unknown_question", arguments='{"question":"Unknown"}'),
        )
        response = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=None, tool_calls=[call]))]
        )
        client.chat.completions.create.return_value = response
        with patch("app.execute_tool_call", return_value={"ok": True}) as execute:
            with self.assertRaises(gr.Error):
                request_llm_response(
                    client,
                    "test-model",
                    [],
                    enabled_tools=get_enabled_tools(False, True),
                )

        self.assertEqual(execute.call_count, 3)
        self.assertEqual(client.chat.completions.create.call_count, 4)
        self.assertEqual(client.chat.completions.create.call_args.kwargs["tool_choice"], "none")

    def test_failed_tool_is_not_reported_as_saved_even_if_model_claims_it(self) -> None:
        client = Mock()
        call = SimpleNamespace(
            id="call_1",
            function=SimpleNamespace(name="record_unknown_question", arguments="{"),
        )
        client.chat.completions.create.side_effect = [
            SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=None, tool_calls=[call]))]
            ),
            SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content="Saved!", tool_calls=None))]
            ),
        ]

        with self.assertRaises(gr.Error) as error:
            request_llm_response(
                client,
                "test-model",
                [],
                enabled_tools=get_enabled_tools(False, True),
            )

        self.assertIn("action failed", str(error.exception))
        follow_up = client.chat.completions.create.call_args_list[1].kwargs["messages"]
        self.assertFalse(json.loads(follow_up[-1]["content"])["ok"])


if __name__ == "__main__":
    unittest.main()
