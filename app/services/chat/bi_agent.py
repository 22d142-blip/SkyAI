from __future__ import annotations

from app.domain.models import AnswerPacket
from app.services.analytics.metrics_service import MetricsService
from app.services.chat.llm_narrator import LLMNarrator
from app.services.leadership.briefing_service import LeadershipBriefingService
from app.services.monday.board_repository import MondayBoardRepository
from app.services.normalization.cleaners import DataNormalizer
from app.services.query.nlu_service import QueryUnderstandingService


class BusinessIntelligenceAgent:
    def __init__(
        self,
        board_repository: MondayBoardRepository,
        normalizer: DataNormalizer,
        metrics_service: MetricsService,
        query_service: QueryUnderstandingService,
        leadership_service: LeadershipBriefingService,
        llm_narrator: LLMNarrator | None = None,
    ) -> None:
        self._repo = board_repository
        self._normalizer = normalizer
        self._metrics_service = metrics_service
        self._query_service = query_service
        self._leadership_service = leadership_service
        self._llm_narrator = llm_narrator

    async def answer(self, question: str, deals_board_id: str, work_orders_board_id: str, limit: int) -> AnswerPacket:
        deals_rows = await self._repo.get_board_items(deals_board_id, limit)
        work_rows = await self._repo.get_board_items(work_orders_board_id, limit)

        deals, deals_quality = self._normalizer.normalize_deals(deals_rows)
        work_orders, wo_quality = self._normalizer.normalize_work_orders(work_rows)

        metrics = self._metrics_service.build_metrics(deals, work_orders)
        intent = self._query_service.parse(question)

        caveats = [
            f"Dropped {deals_quality.dropped_rows + wo_quality.dropped_rows} malformed/header-like rows.",
            f"Estimated null-rate across parsed fields: {max(deals_quality.null_rate, wo_quality.null_rate):.2%}.",
        ]
        caveats.extend((deals_quality.warnings + wo_quality.warnings)[:4])

        assumptions = []
        if intent.timeframe is None:
            assumptions.append("No timeframe specified, defaulted to current quarter context.")
        if intent.sector is None:
            assumptions.append("No sector specified, used all sectors.")

        response = self._build_response(question, intent, metrics)
        if self._llm_narrator is not None:
            llm_response = await self._llm_narrator.narrate(question=question, metrics=metrics, caveats=caveats)
            if llm_response:
                response = llm_response
        return AnswerPacket(answer=response, assumptions=assumptions, caveats=caveats, metrics=metrics)

    def _build_response(self, question: str, intent, metrics: dict) -> str:
        if "leadership update" in question.lower() or "leadership" in question.lower():
            return self._leadership_service.build_weekly_brief(metrics)

        if intent.asks_pipeline:
            return (
                f"Pipeline view for {metrics['current_quarter']}: "
                f"open pipeline is INR {metrics['open_pipeline_value']:.2f}, "
                f"weighted pipeline is INR {metrics['weighted_pipeline_value']:.2f}, "
                f"and current-quarter open pipeline is INR {metrics['current_quarter_open_pipeline']:.2f}. "
                f"Top sectors by open value: {self._top_sectors(metrics)}."
            )

        if intent.asks_revenue:
            return (
                f"Cash and billing posture: total receivables are INR {metrics['work_order_receivables']:.2f}. "
                f"This indicates collection follow-up priority while sustaining execution throughput."
            )

        if intent.asks_ops:
            return (
                f"Operationally, there are {metrics['ongoing_work_orders']} ongoing work orders. "
                f"Stage distribution in deals suggests where pre-sales and delivery handoffs may bottleneck."
            )

        return (
            "I can help with pipeline, revenue/collections, sector trends, and operational delivery. "
            "Ask a focused question like 'How is renewables pipeline this quarter?'"
        )

    def _top_sectors(self, metrics: dict) -> str:
        sectors = list(metrics.get("sector_pipeline", {}).items())[:3]
        return ", ".join(f"{name} (INR {value:.2f})" for name, value in sectors) or "No sector data"
