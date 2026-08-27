"""
audit_engine.py
----------------
منطق المطابقة المالية (Audit Logic) البحت - دوال حسابية فقط،
لا اتصال بأي API هنا، وهذا يسهّل اختبار المنطق بمعزل عن Google/الذكاء الاصطناعي.
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict


@dataclass
class AuditResult:
    report_date: Optional[str]

    cashier_cash: float
    cashier_card: float

    sheet_remaining_cash: float
    sheet_expenses_total: float
    sheet_expected_cash: float

    cash_difference: float
    card_difference: Optional[float]

    cash_matched: bool
    card_matched: bool
    is_matched: bool

    expenses_details: List[Dict] = field(default_factory=list)


def run_audit(
    cashier_data: dict,
    sheet_row: dict,
    expenses_list: list,
    col_remaining_cash: str,
    col_expenses_total: str,
    col_card_sales: str,
    cash_tolerance: float = 0.01,
    card_tolerance: float = 0.01,
) -> AuditResult:
    """
    القاعدة الأساسية:
        الكاش المتوقع = الكاش المتبقي في الشيت + مجموع المصاريف المسجلة
        الفرق = كاش الكاشير (من تقرير الـ Z) - الكاش المتوقع
    مطابق فقط إذا كان |الفرق| <= الهامش المسموح به.
    """

    def _to_float(value, default=0.0):
        try:
            if value in (None, ""):
                return default
            return float(str(value).replace(",", "").strip())
        except (ValueError, TypeError):
            return default

    cashier_cash = _to_float(cashier_data.get("cash_sales"))
    cashier_card = _to_float(cashier_data.get("card_sales"))

    remaining_cash = _to_float(sheet_row.get(col_remaining_cash))
    expenses_total = _to_float(sheet_row.get(col_expenses_total))

    expected_cash = remaining_cash + expenses_total
    cash_diff = round(cashier_cash - expected_cash, 2)
    cash_matched = abs(cash_diff) <= cash_tolerance

    card_diff = None
    card_matched = True
    if col_card_sales in sheet_row and sheet_row.get(col_card_sales) not in (None, ""):
        sheet_card = _to_float(sheet_row.get(col_card_sales))
        card_diff = round(cashier_card - sheet_card, 2)
        card_matched = abs(card_diff) <= card_tolerance

    return AuditResult(
        report_date=cashier_data.get("report_date"),
        cashier_cash=cashier_cash,
        cashier_card=cashier_card,
        sheet_remaining_cash=remaining_cash,
        sheet_expenses_total=expenses_total,
        sheet_expected_cash=expected_cash,
        cash_difference=cash_diff,
        card_difference=card_diff,
        cash_matched=cash_matched,
        card_matched=card_matched,
        is_matched=cash_matched and card_matched,
        expenses_details=expenses_list,
    )
