from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any


@dataclass(slots=True)
class DealRecord:
    deal_name: str
    owner_code: str | None
    client_code: str | None
    deal_status: str | None
    closure_probability: str | None
    deal_value: float | None
    tentative_close_date: date | None
    close_date: date | None
    deal_stage: str | None
    product_deal: str | None
    sector: str | None
    created_date: date | None
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class WorkOrderRecord:
    deal_name: str
    customer_code: str | None
    serial_no: str | None
    execution_status: str | None
    data_delivery_date: date | None
    po_date: date | None
    probable_start_date: date | None
    probable_end_date: date | None
    owner_code: str | None
    sector: str | None
    work_type: str | None
    amount_excl_gst: float | None
    billed_value_excl_gst: float | None
    collected_incl_gst: float | None
    receivable_amount: float | None
    collection_status: str | None
    billing_status: str | None
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class DataQualityReport:
    dropped_rows: int
    repaired_fields: int
    null_rate: float
    warnings: list[str]


@dataclass(slots=True)
class AnswerPacket:
    answer: str
    assumptions: list[str]
    caveats: list[str]
    metrics: dict[str, Any]
