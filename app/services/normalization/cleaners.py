from __future__ import annotations

from datetime import date
from typing import Any

from dateutil import parser

from app.domain.models import DataQualityReport, DealRecord, WorkOrderRecord


class DataNormalizer:
    def __init__(self) -> None:
        self._dropped_rows = 0
        self._repaired_fields = 0
        self._total_fields = 0
        self._null_fields = 0
        self._warnings: list[str] = []

    def normalize_deals(self, rows: list[dict[str, Any]]) -> tuple[list[DealRecord], DataQualityReport]:
        clean: list[DealRecord] = []
        for row in rows:
            if self._looks_like_header_row(row):
                self._dropped_rows += 1
                continue
            normalized_row = self._normalized_row(row)
            deal = DealRecord(
                deal_name=self._text(self._pick(normalized_row, "dealname", "itemname", "name")) or "Unknown Deal",
                owner_code=self._text(self._pick(normalized_row, "ownercode", "owner")),
                client_code=self._text(self._pick(normalized_row, "clientcode", "customernamecode", "customercode")),
                deal_status=self._text(self._pick(normalized_row, "dealstatus", "status")),
                closure_probability=self._text(self._pick(normalized_row, "closureprobability", "probability")),
                deal_value=self._number(self._pick(normalized_row, "maskeddealvalue", "dealvalue", "amount")),
                tentative_close_date=self._date(self._pick(normalized_row, "tentativeclosedate", "expectedclosedate")),
                close_date=self._date(self._pick(normalized_row, "closedatea", "closedate", "actualclosedate")),
                deal_stage=self._text(self._pick(normalized_row, "dealstage", "stage")),
                product_deal=self._text(self._pick(normalized_row, "productdeal", "product")),
                sector=self._normalize_sector(self._pick(normalized_row, "sectorservice", "sector")),
                created_date=self._date(self._pick(normalized_row, "createddate")),
                raw=row,
            )
            clean.append(deal)
        return clean, self._report()

    def normalize_work_orders(self, rows: list[dict[str, Any]]) -> tuple[list[WorkOrderRecord], DataQualityReport]:
        clean: list[WorkOrderRecord] = []
        for row in rows:
            if self._looks_like_header_row(row):
                self._dropped_rows += 1
                continue
            normalized_row = self._normalized_row(row)
            wo = WorkOrderRecord(
                deal_name=self._text(self._pick(normalized_row, "dealnamemasked", "dealname", "itemname", "name"))
                or "Unknown Work Order",
                customer_code=self._text(self._pick(normalized_row, "customernamecode", "customercode")),
                serial_no=self._text(self._pick(normalized_row, "serial", "serialno")),
                execution_status=self._text(self._pick(normalized_row, "executionstatus", "status")),
                data_delivery_date=self._date(self._pick(normalized_row, "datadeliverydate")),
                po_date=self._date(self._pick(normalized_row, "dateofpoloi", "podate")),
                probable_start_date=self._date(self._pick(normalized_row, "probablestartdate")),
                probable_end_date=self._date(self._pick(normalized_row, "probableenddate")),
                owner_code=self._text(self._pick(normalized_row, "bdkampersonnelcode", "ownercode", "owner")),
                sector=self._normalize_sector(self._pick(normalized_row, "sector", "sectorservice")),
                work_type=self._text(self._pick(normalized_row, "typeofwork", "worktype")),
                amount_excl_gst=self._number(
                    self._pick(normalized_row, "amountinrupeesexclofgstmasked", "amountexclgst", "amount")
                ),
                billed_value_excl_gst=self._number(
                    self._pick(normalized_row, "billedvalueinrupeesexclofgstmasked", "billedvalue")
                ),
                collected_incl_gst=self._number(
                    self._pick(normalized_row, "collectedamountinrupeesinclofgstmasked", "collectedamount")
                ),
                receivable_amount=self._number(self._pick(normalized_row, "amountreceivablemasked", "receivableamount")),
                collection_status=self._text(self._pick(normalized_row, "collectionstatus")),
                billing_status=self._text(self._pick(normalized_row, "billingstatus")),
                raw=row,
            )
            clean.append(wo)
        return clean, self._report()

    def _text(self, value: Any) -> str | None:
        self._total_fields += 1
        if value is None:
            self._null_fields += 1
            return None
        parsed = str(value).strip()
        if not parsed or parsed.lower() in {"nan", "none", "null", "#value!"}:
            self._null_fields += 1
            if parsed.lower() == "#value!":
                self._warnings.append("Encountered spreadsheet #VALUE! token.")
            return None
        return parsed

    def _number(self, value: Any) -> float | None:
        raw = self._text(value)
        if raw is None:
            return None
        normalized = raw.replace(",", "").replace(" ", "")
        if normalized.endswith("HA") or normalized.endswith("KM") or normalized.endswith("MW"):
            normalized = normalized[:-2]
            self._repaired_fields += 1
        try:
            return float(normalized)
        except ValueError:
            self._warnings.append(f"Non-numeric value ignored: {raw}")
            self._null_fields += 1
            return None

    def _date(self, value: Any) -> date | None:
        raw = self._text(value)
        if raw is None:
            return None
        try:
            return parser.parse(raw, dayfirst=False).date()
        except (ValueError, TypeError):
            self._warnings.append(f"Invalid date ignored: {raw}")
            self._null_fields += 1
            return None

    def _normalize_sector(self, value: Any) -> str | None:
        raw = self._text(value)
        if raw is None:
            return None
        return raw.strip().title()

    def _looks_like_header_row(self, row: dict[str, Any]) -> bool:
        joined = " ".join(str(v) for v in row.values() if v is not None).lower()
        return "deal status" in joined and "tentative close date" in joined

    def _normalized_row(self, row: dict[str, Any]) -> dict[str, Any]:
        normalized: dict[str, Any] = {}
        for key, value in row.items():
            normalized[self._normalize_key(str(key))] = value
        return normalized

    def _pick(self, normalized_row: dict[str, Any], *aliases: str) -> Any:
        for alias in aliases:
            value = normalized_row.get(alias)
            if value is not None and str(value).strip() != "":
                return value
        return None

    def _normalize_key(self, value: str) -> str:
        return "".join(ch.lower() for ch in value if ch.isalnum())

    def _report(self) -> DataQualityReport:
        null_rate = 0.0 if self._total_fields == 0 else self._null_fields / self._total_fields
        deduped = list(dict.fromkeys(self._warnings))
        return DataQualityReport(
            dropped_rows=self._dropped_rows,
            repaired_fields=self._repaired_fields,
            null_rate=round(null_rate, 4),
            warnings=deduped[:8],
        )
