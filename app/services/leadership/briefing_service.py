from __future__ import annotations

from typing import Any


class LeadershipBriefingService:
    """
    Interprets 'leadership updates' as a concise weekly executive brief:
    pipeline health, execution risk, and cash/collections posture.
    """

    def build_weekly_brief(self, metrics: dict[str, Any]) -> str:
        top_sector = next(iter(metrics.get("sector_pipeline", {"Unknown": 0}).items()))
        return (
            f"Leadership Weekly Brief:\n"
            f"- Open pipeline: INR {metrics['open_pipeline_value']:.2f} "
            f"(weighted: INR {metrics['weighted_pipeline_value']:.2f}).\n"
            f"- This quarter open pipeline: INR {metrics['current_quarter_open_pipeline']:.2f}.\n"
            f"- Largest sector contribution: {top_sector[0]} at INR {top_sector[1]:.2f}.\n"
            f"- Ongoing work orders: {metrics['ongoing_work_orders']}.\n"
            f"- Total receivables exposure: INR {metrics['work_order_receivables']:.2f}.\n"
            f"- Action focus: chase collections on high receivable accounts and de-risk stalled deals."
        )
