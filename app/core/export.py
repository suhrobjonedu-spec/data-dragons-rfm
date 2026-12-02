"""Excel "campaign pack": everything the marketing team needs to run the plan.

One workbook with
- Plan       : the budget plan (one row per segment) and the assumptions used
- Reward     : the customers who get loyalty rewards, best first
- Win back   : the customers who get win-back e-mails, best first
- Nurture    : the customers who get automated nurture e-mails
- Let go     : customers with no paid budget (for completeness)

"In budget" = True for the customers the plan can pay for: inside a segment that is
only partly funded, the highest-spending customers are funded first.
"""
from __future__ import annotations

from io import BytesIO

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .config import ACTION_COLOR, ACTIONS

HEADER_FILL = "1F3B57"


def customer_lists(rfm: pd.DataFrame, plan: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """One customer table per action, sorted by spend, with an 'In budget' flag."""
    funded = plan.set_index("Segment")["Customers funded"] if not plan.empty else pd.Series(dtype=int)
    table = rfm.reset_index().assign(Segment=lambda d: d["Segment"].astype(str))
    table = table.sort_values(["Segment", "Monetary"], ascending=[True, False])
    table["RankInSegment"] = table.groupby("Segment").cumcount() + 1
    table["In budget"] = table["RankInSegment"] <= table["Segment"].map(funded).fillna(0)
    cols = ["CustomerID", "Segment", "In budget", "Country", "Recency", "Frequency", "Monetary",
            "AvgOrderValue", "R_Score", "F_Score", "M_Score", "LastPurchase"]
    out = {}
    for action in ACTIONS:
        part = table[table["Action"] == action].sort_values(["In budget", "Monetary"], ascending=[False, False])
        out[action] = part[cols].rename(columns={
            "Recency": "Days since last order", "Frequency": "Orders", "Monetary": "Total spend (£)",
            "AvgOrderValue": "Avg order (£)", "R_Score": "R", "F_Score": "F", "M_Score": "M",
            "LastPurchase": "Last order"})
    return out


def campaign_workbook(rfm: pd.DataFrame, plan: pd.DataFrame, assumptions: dict[str, str],
                      period_label: str) -> bytes:
    """Build the Excel file in memory and return its bytes (for st.download_button)."""
    lists = customer_lists(rfm, plan)
    plan_view = plan.rename(columns={
        "Yearly revenue per customer": "Yearly revenue per customer (£)", "Cost per customer": "Cost per customer (£)",
        "Expected gain per customer": "Expected gain per customer (£)", "Return per £1": "£ back per £1",
        "Budget": "Budget (£)", "Expected revenue": "Expected extra revenue (£)"}).round(2)
    notes = pd.DataFrame({"Setting": ["Data", *assumptions.keys()],
                          "Value": [period_label, *assumptions.values()]})

    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        plan_view.to_excel(writer, sheet_name="Plan", index=False, startrow=0)
        notes.to_excel(writer, sheet_name="Plan", index=False, startrow=len(plan_view) + 3)
        for action, frame in lists.items():
            frame.to_excel(writer, sheet_name=action, index=False)

        for ws in writer.book.worksheets:
            colour = ACTION_COLOR.get(ws.title, "#" + HEADER_FILL).lstrip("#")
            for cell in ws[1]:
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill("solid", fgColor=colour)
                cell.alignment = Alignment(vertical="center", wrap_text=True)
            ws.freeze_panes = "A2"
            for idx, column in enumerate(ws.iter_cols(min_row=1, max_row=min(ws.max_row, 200)), start=1):
                width = max(len(str(c.value)) if c.value is not None else 0 for c in column)
                ws.column_dimensions[get_column_letter(idx)].width = min(max(10, width + 2), 45)
            for row in ws.iter_rows(min_row=2):
                for cell in row:
                    header = ws.cell(row=1, column=cell.column).value or ""
                    if "£" in str(header) and isinstance(cell.value, (int, float)):
                        cell.number_format = "#,##0.00" if "per £1" in str(header) else "#,##0"
                    elif header == "Last order":
                        cell.number_format = "dd mmm yyyy"
        plan_ws = writer.book["Plan"]
        notes_header = len(plan_view) + 4
        for cell in plan_ws[notes_header]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor=HEADER_FILL)
    return buffer.getvalue()
