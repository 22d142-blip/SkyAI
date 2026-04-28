from __future__ import annotations

from collections import defaultdict
from datetime import date

from app.domain.models import DealRecord, WorkOrderRecord


class MetricsService:
    def build_metrics(self, deals: list[DealRecord], work_orders: list[WorkOrderRecord]) -> dict:
        today = date.today()
        current_quarter = (today.month - 1) // 3 + 1
        current_year = today.year

        pipeline_open_value = 0.0
        weighted_pipeline_value = 0.0
        sector_totals: dict[str, float] = defaultdict(float)
        stage_counts: dict[str, int] = defaultdict(int)

        for d in deals:
            if (d.deal_status or "").lower() == "open":
                value = d.deal_value or 0.0
                pipeline_open_value += value
                stage_counts[d.deal_stage or "Unknown"] += 1
                sector_totals[d.sector or "Unknown"] += value
                prob = self._probability_weight(d.closure_probability)
                weighted_pipeline_value += value * prob

        receivables_total = sum((w.receivable_amount or 0.0) for w in work_orders)
        ongoing_work_orders = sum(1 for w in work_orders if (w.execution_status or "").lower().startswith("ongoing"))

        current_q_pipeline = 0.0
        for d in deals:
            if d.tentative_close_date and d.tentative_close_date.year == current_year:
                q = (d.tentative_close_date.month - 1) // 3 + 1
                if q == current_quarter and (d.deal_status or "").lower() == "open":
                    current_q_pipeline += d.deal_value or 0.0

        return {
            "current_quarter": f"Q{current_quarter} {current_year}",
            "open_pipeline_value": round(pipeline_open_value, 2),
            "weighted_pipeline_value": round(weighted_pipeline_value, 2),
            "current_quarter_open_pipeline": round(current_q_pipeline, 2),
            "sector_pipeline": dict(sorted(sector_totals.items(), key=lambda kv: kv[1], reverse=True)),
            "stage_counts": dict(stage_counts),
            "work_order_receivables": round(receivables_total, 2),
            "ongoing_work_orders": ongoing_work_orders,
        }

    def _probability_weight(self, value: str | None) -> float:
        mapping = {"high": 0.8, "medium": 0.5, "low": 0.25}
        if not value:
            return 0.4
        return mapping.get(value.strip().lower(), 0.4)
