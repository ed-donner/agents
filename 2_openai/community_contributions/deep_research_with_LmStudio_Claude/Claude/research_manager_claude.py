"""Orquestador de investigación profunda para Claude Agent SDK."""
import asyncio
import logging
import os
from uuid import uuid4

from search_agent_claude import search_agent
from planner_agent_claude import planner_agent, WebSearchItem, WebSearchPlan
from writer_agent_claude import writer_agent, ReportData
from email_agent_claude import email_agent

logger = logging.getLogger(__name__)


class ResearchManager:
    async def run(self, query: str):
        """Genera estados y el informe final para la interfaz Gradio."""
        query = query.strip()
        if not query:
            yield "Introduce una consulta para investigar."
            return
        run_id = uuid4().hex[:12]
        print(f"Investigación {run_id} iniciada.")
        yield f"Investigación {run_id}: planificando búsquedas..."
        try:
            search_plan = await self.plan_searches(query)
            yield "Búsquedas planificadas, iniciando búsqueda..."
            search_results = await self.perform_searches(search_plan)
            if not search_results:
                yield "No se obtuvieron fuentes válidas. Investigación detenida."
                return
            missing = len(search_plan.searches) - len(search_results)
            if missing:
                search_results.append(f"Aviso: {missing} búsquedas fallaron; evidencia parcial.")
            yield "Búsquedas terminadas, escribiendo informe..."
            report = await self.write_report(query, search_results)
        except Exception as exc:
            logger.exception("Error de investigación")
            yield f"Investigación detenida: {type(exc).__name__}. Consulta la consola."
            return

        yield "Informe escrito, procesando el correo..."
        try:
            email_status = await self.send_email(report)
        except Exception as exc:
            logger.exception("No se confirmó el envío")
            email_status = f"No se confirmó el envío del correo ({type(exc).__name__})."
        yield email_status
        yield report.markdown_report + "\n\n---\n" + email_status

    async def plan_searches(self, query: str) -> WebSearchPlan:
        return await planner_agent(query)

    async def perform_searches(self, search_plan: WebSearchPlan) -> list[str]:
        # LM Studio: se recomienda 1 para evitar saturar VRAM.
        # Claude: se permiten hasta 3 búsquedas simultáneas por defecto.
        semaphore = asyncio.Semaphore(max(1, int(os.getenv("SEARCH_CONCURRENCY", "3"))))

        async def limited_search(item: WebSearchItem):
            async with semaphore:
                return await self.search(item)

        tasks = [asyncio.create_task(limited_search(item)) for item in search_plan.searches]
        results = []
        try:
            for index, task in enumerate(asyncio.as_completed(tasks), 1):
                result = await task
                if result:
                    results.append(result)
                print(f"Búsquedas terminadas: {index}/{len(tasks)}")
        finally:
            for task in tasks:
                if not task.done():
                    task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
        return results

    async def search(self, item: WebSearchItem) -> str | None:
        try:
            return await search_agent(item.query, item.reason)
        except Exception:
            logger.exception("Búsqueda fallida")
            return None

    async def write_report(self, query: str, search_results: list[str]) -> ReportData:
        return await writer_agent(query, search_results)

    async def send_email(self, report: ReportData) -> str:
        return await email_agent(report.markdown_report)
