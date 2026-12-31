"""Pruebas aisladas: no cargan LM Studio ni envían correos."""
import asyncio
import sys
import types
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Simula únicamente dependencias externas/no incluidas en el paquete.
async def fake_agent(instructions, task, *, output_type, **kwargs):
    fields = output_type.model_fields
    if "searches" in fields:
        count = output_type.model_json_schema()["properties"]["searches"]["minItems"]
        return SimpleNamespace(output=output_type(searches=[{"reason": "test", "query": str(i)} for i in range(count)]))
    if "needs_clarification" in fields:
        return SimpleNamespace(output=output_type(needs_clarification="ambigua" in task, question="¿En qué país?" if "ambigua" in task else ""))
    return SimpleNamespace(output=output_type(short_summary="simulado", markdown_report="# Informe simulado", follow_up_questions=[]))

stub_runner = types.ModuleType("common.run_agent")
stub_runner.run_agent_async = fake_agent
sys.modules["common.run_agent"] = stub_runner
stub_config = types.ModuleType("common.config")
stub_config.load_config = lambda: None
sys.modules["common.config"] = stub_config

called = {"search": 0, "email": 0}

async def fake_search(query, reason):
    called["search"] += 1
    return "Evidencia simulada " + query

async def fake_email(report):
    called["email"] += 1
    return "Correo simulado (NO enviado)"

for name, fn in [("search_agent", fake_search), ("email_agent", fake_email)]:
    path = f"LmStudio.{name}_lm"
    mod = types.ModuleType(path)
    setattr(mod, name, fn)
    sys.modules[path] = mod

# El frontend real no se construye aquí: prueba las funciones callback y el estado.
gradio_stub = types.ModuleType("gradio")
gradio_stub.update = lambda **kwargs: kwargs
sys.modules["gradio"] = gradio_stub

from common.dev_log import dev_print, get_logger, stream_events
from common.research_settings import ResearchSettings
from LmStudio.planner_agent_lm import planner_agent, plan_schema
from LmStudio.research_manager_lm import ResearchManager
from LmStudio.deep_research_lm import prepare_and_run, continue_run


class UpgradeTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        called.update(search=0, email=0)

    async def test_clamp_and_exact_schema(self):
        self.assertEqual(ResearchSettings(1, 100).searches, 3)
        self.assertEqual(ResearchSettings(99, 9000).target_words, 2000)
        self.assertEqual(len((await planner_agent("test", 10)).searches), 10)
        self.assertEqual(len((await planner_agent("test", 3)).searches), 3)
        with self.assertRaises(ValidationError):
            plan_schema(10)(searches=[{"query": "x", "reason": "x"}] * 3)

    async def test_log_streaming_and_session_isolation(self):
        async def collect(label):
            async def work(publish):
                get_logger("test").info("%s-log", label)
                await asyncio.to_thread(dev_print, f"{label}-print")
                publish("report", label)
            return [x async for x in stream_events(work)]
        a, b = await asyncio.gather(collect("uno"), collect("dos"))
        self.assertIn(("log", "uno-print"), a)
        self.assertNotIn(("log", "dos-print"), a)
        self.assertIn(("log", "dos-print"), b)
        self.assertEqual(a[-1], ("report", "uno"))

    async def test_question_waits_before_start_and_preserves_settings(self):
        snapshots = [x async for x in prepare_and_run("Consulta ambigua", 5, 800, True, "Log previo")]
        state = snapshots[-1][2]
        self.assertEqual(state.settings.searches, 5)
        self.assertEqual(state.clarification_question, "¿En qué país?")
        self.assertEqual(called, {"search": 0, "email": 0})
        self.assertIn("Log previo", snapshots[-1][0])
        self.assertEqual(state.resolved_query("España"), "Consulta ambigua\n\nAclaración del usuario: España")
        continuations = [x async for x in continue_run(state, "España", snapshots[-1][0])]
        self.assertEqual(called, {"search": 5, "email": 1})
        self.assertIn("Informe simulado", continuations[-1][1])
        self.assertIn("Búsquedas terminadas: 5/5", continuations[-1][0])
        self.assertIsNone(continuations[-1][2])

    async def test_clear_query_starts_automatically(self):
        snapshots = [x async for x in prepare_and_run("Consulta clara", 3, 500, True, "")]
        self.assertEqual(called, {"search": 3, "email": 1})
        self.assertIn("Informe simulado", snapshots[-1][1])
        self.assertIn("no se necesita aclaración", snapshots[-1][0])

    async def test_partial_search_and_email_error(self):
        async def flaky_search(query, reason):
            if query == "0":
                raise RuntimeError("fallo simulado")
            return "evidencia simulada"
        async def email_error(report):
            raise RuntimeError("fallo de correo simulado")
        with patch("LmStudio.research_manager_lm.search_agent", flaky_search), patch("LmStudio.research_manager_lm.email_agent", email_error):
            snapshots = [x async for x in prepare_and_run("Consulta clara", 3, 500, False, "")]
        self.assertIn("evidencia parcial", snapshots[-1][0])
        self.assertIn("No se confirmó el envío", snapshots[-1][1])
        self.assertIn("Informe simulado", snapshots[-1][1])
        self.assertTrue(any(x[1] == "# Informe simulado" for x in snapshots))


if __name__ == "__main__":
    unittest.main()
