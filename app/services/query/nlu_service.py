from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class QueryIntent:
    asks_pipeline: bool
    asks_revenue: bool
    asks_ops: bool
    sector: str | None
    timeframe: str | None


class QueryUnderstandingService:
    _sectors = [
        "Mining",
        "Renewables",
        "Railways",
        "Powerline",
        "Construction",
        "Others",
        "Tender",
        "Dsp",
        "Manufacturing",
        "Aviation",
    ]

    def parse(self, question: str) -> QueryIntent:
        q = question.lower()
        sector = None
        for s in self._sectors:
            if s.lower() in q:
                sector = s
                break

        timeframe = None
        if "this quarter" in q or "current quarter" in q:
            timeframe = "current_quarter"
        elif "this month" in q:
            timeframe = "current_month"
        elif "this year" in q:
            timeframe = "current_year"

        return QueryIntent(
            asks_pipeline=("pipeline" in q or "deal" in q),
            asks_revenue=("revenue" in q or "billing" in q or "collection" in q),
            asks_ops=("work order" in q or "execution" in q or "ops" in q),
            sector=sector,
            timeframe=timeframe,
        )
