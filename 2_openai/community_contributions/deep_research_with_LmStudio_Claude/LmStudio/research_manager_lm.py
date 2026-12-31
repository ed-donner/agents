"""Orquestación del briefing, investigación, informe y envío para LM Studio."""
import asyncio
import os
from typing import AsyncIterator
from uuid import uuid4

from common.dev_log import get_logger
from common.research_settings import PreparedResearch, ResearchSettings
from .search_agent_lm import search_agent
from .planner_agent_lm import planner_agent, WebSearchItem, WebSearchPlan
from .writer_agent_lm import writer_agent, ReportData
from .email_agent_lm import email_agent
from .refiner_agent_lm import refiner_agent

logger = get_logger(__name__)


class ResearchManager:
    async def prepare(self, query: str, settings: ResearchSettings) -> PreparedResearch:
        """Fase previa: parámetros validados y, en su caso, una aclaración."""
        query = query.strip()
        if not query:
            raise ValueError("Introduce una consulta para investigar.")
        logger.info("Configuración: %d búsquedas; objetivo %d palabras.", settings.searches, settings.target_words)
        if not settings.use_refiner:
            logger.info("Evaluación de ambigüedad desactivada.")
            return PreparedResearch(query, settings)
        logger.info("Refiner: evaluando si la consulta necesita aclaración...")
        try:
            assessment = await refiner_agent(query)
            question = assessment.question.strip() if assessment.needs_clarification else ""
        except Exception:
            logger.exception("Refiner no disponible; se conserva la consulta original.")
            return PreparedResearch(query, settings)
        if question:
            logger.info("Refiner: esperando una aclaración del usuario.")
        else:
            logger.info("Refiner: no se necesita aclaración adicional.")
        return PreparedResearch(query, settings, question)

    async def run(self, query: str, settings: ResearchSettings | None = None) -> AsyncIterator[str]:
        """Después de preparar la tarea. Los yields son únicamente informes."""
        settings = settings or ResearchSettings()
        query = query.strip()
        if not query:
            logger.warning("Introduce una consulta para investigar.")
            return
        run_id = uuid4().hex[:12]
        logger.info("Investigación %s iniciada. Planificando búsquedas...", run_id)
        try:
            search_plan = await self.plan_searches(query, settings)
            logger.info("%d búsquedas planificadas; iniciando búsqueda...", len(search_plan.searches))
            search_results = await self.perform_searches(search_plan)
            if not search_results:
                logger.warning("No se obtuvieron fuentes válidas. Investigación detenida.")
                return
            missing = len(search_plan.searches) - len(search_results)
            if missing:
                search_results.append(f"Aviso: {missing} búsquedas fallaron; evidencia parcial.")
                logger.warning("%d búsquedas fallaron; evidencia parcial.", missing)
            logger.info("Búsquedas terminadas, escribiendo informe...")
            report = await self.write_report(query, search_results, settings)
            if not report or not report.markdown_report.strip():
                logger.error("No se ha generado un informe válido.")
                return
        except Exception:
            logger.exception("Error de investigación")
            return
        logger.info("Informe generado correctamente.")
        yield report.markdown_report
        logger.info("[EMAIL] Iniciando agente de correo...")
        try:
            email_status = await self.send_email(report)
        except Exception as exc:
            logger.exception("No se confirmó el envío")
            email_status = f"No se confirmó el envío del correo ({type(exc).__name__})."
        logger.info("[EMAIL] %s", email_status)
        yield report.markdown_report + "\n\n---\n" + email_status

    async def plan_searches(self, query: str, settings: ResearchSettings) -> WebSearchPlan:
        return await planner_agent(query, settings.searches)

    async def perform_searches(self, search_plan: WebSearchPlan) -> list[str]:
        semaphore = asyncio.Semaphore(max(1, int(os.getenv("SEARCH_CONCURRENCY", "1"))))

        async def limited_search(item: WebSearchItem) -> str | None:
            async with semaphore:
                return await self.search(item)

        tasks = [asyncio.create_task(limited_search(item)) for item in search_plan.searches]
        results = []
        try:
            for index, task in enumerate(asyncio.as_completed(tasks), 1):
                result = await task
                if result:
                    results.append(result)
                logger.info("Búsquedas terminadas: %d/%d", index, len(tasks))
        finally:
            for task in tasks:
                if not task.done():
                    task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
        return results

    async def search(self, item: WebSearchItem) -> str | None:
        try:
            logger.info("Search: %s", item.query)
            return await search_agent(item.query, item.reason)
        except Exception:
            logger.exception("Búsqueda fallida")
            return None

    async def write_report(self, query: str, search_results: list[str], settings: ResearchSettings) -> ReportData:
        return await writer_agent(query, search_results, settings.target_words)

    async def send_email(self, report: ReportData) -> str:
        return await email_agent(report.markdown_report)
