"""Recommendations and the loyalty / win-back budget planner.

Every recommendation is computed from the currently filtered data, so the
numbers change with the filters. Assumptions (uplift rates, costs) are named
constants or user inputs - they are planning assumptions, not data.
"""
from __future__ import annotations

import string
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .config import SEGMENT_ACTION, SEGMENTS

# Planning assumptions used on the summary page (editable on the Campaign page)
ASSUMED_REWARD_RETENTION = 0.05     # loyalty rewards keep 5% more of Champions' revenue
ASSUMED_WINBACK_RATE = 0.10         # 10% of contacted lapsed customers come back
ASSUMED_RETENTION_LIFT = 0.05       # +5 percentage points month-1 repeat rate
ASSUMED_CROSS_SELL_UPTAKE = 0.05    # 5% of orders with product A also add product B
ASSUMED_PEAK_LIFT = 0.02            # early campaigns lift September-November revenue by 2%

# Conservative and optimistic values of each assumption. The impact is proportional to
# the assumption, so the range is base impact x (low / base) ... base impact x (high / base).
ASSUMPTION_RANGE = {
    "reward": (ASSUMED_REWARD_RETENTION, 0.02, 0.08),
    "winback": (ASSUMED_WINBACK_RATE, 0.05, 0.15),
    "retention": (ASSUMED_RETENTION_LIFT, 0.02, 0.08),
    "peak": (ASSUMED_PEAK_LIFT, 0.01, 0.03),
    "bundle": (ASSUMED_CROSS_SELL_UPTAKE, 0.02, 0.08),
}


def years_between(start: pd.Timestamp, end: pd.Timestamp) -> float:
    return max((end - start).days + 1, 1) / 365.25


def money(x: float) -> str:
    """£1,234 / £12.3K / £1.23M - short money labels for text."""
    x = float(x)
    if abs(x) >= 1e6:
        return f"£{x / 1e6:.2f}M"
    if abs(x) >= 1e4:
        return f"£{x / 1e3:.0f}K"
    if abs(x) >= 1e3:
        return f"£{x / 1e3:.1f}K"
    return f"£{x:,.0f}"


def pct(x: float, digits: int = 0) -> str:
    return f"{x * 100:.{digits}f}%"


def is_partial_month(month_start: pd.Timestamp, data_end: pd.Timestamp) -> bool:
    """True when the data stops before the end of this month (e.g. 1-9 Dec 2011)."""
    month_end = month_start + pd.offsets.MonthEnd(0)
    return data_end.normalize() < month_end.normalize()


def peak_season(monthly: pd.Series, data_end: pd.Timestamp) -> dict:
    """Peak calendar month and the September-November share, using complete months only."""
    full = monthly
    if len(monthly) > 1 and is_partial_month(monthly.index.max(), data_end):
        full = monthly.iloc[:-1]
    by_month = full.groupby(full.index.month).mean()
    peak_month = int(by_month.idxmax())
    sep_nov = full[full.index.month.isin([9, 10, 11])].sum()
    return {
        "peak_month": peak_month,
        "peak_month_name": pd.Timestamp(2000, peak_month, 1).strftime("%B"),
        "peak_value": float(full[full.index.month == peak_month].max()),
        "sep_nov_share": float(sep_nov / full.sum()) if full.sum() else 0.0,
        "sep_nov_yearly": float(sep_nov / max(full[full.index.month.isin([9, 10, 11])].index.year.nunique(), 1)),
        "peak_vs_avg": float(by_month.max() / by_month.mean()) if by_month.mean() else 0.0,
    }


@dataclass
class Recommendation:
    title: str
    finding: str
    action: str
    impact: str
    impact_value: float           # yearly £ under the base assumption
    key: str = ""                 # which assumption drives it (see ASSUMPTION_RANGE)
    short: str = ""               # short label for charts
    low: float = 0.0              # yearly £ under the conservative assumption
    high: float = 0.0             # yearly £ under the optimistic assumption

    def add_range(self) -> "Recommendation":
        base, lo, hi = ASSUMPTION_RANGE[self.key]
        self.low, self.high = self.impact_value * lo / base, self.impact_value * hi / base
        self.impact += (f" Range: {money(self.low)}–{money(self.high)} a year "
                        f"({pct(lo)}–{pct(hi)} instead of {pct(base)}).")
        return self


def build_recommendations(seg_summary: pd.DataFrame, years: float, top20_share: float,
                          month1_retention: float | None, monthly: pd.Series,
                          data_end: pd.Timestamp, repeat_customer_yearly: float,
                          bundles: dict | None,
                          natural_winback: float | None = None) -> list[Recommendation]:
    """3-5 recommendations, each tied to a number and an estimated impact.

    repeat_customer_yearly: median yearly spend of customers with 2+ orders
    bundles: summary of the strongest product pairs (see bundle_opportunity)
    natural_winback: share of lapsed customers who came back WITHOUT a campaign
                     in the back-test (see validation.py), or None
    """
    recs: list[Recommendation] = []
    s = seg_summary

    # 1. Protect the best customers with loyalty rewards
    champ = s.loc["Champions"]
    loyal = s.loc["Loyal Customers"]
    reward_rev = (champ["Revenue"] + loyal["Revenue"]) / years
    if champ["Customers"] > 0:
        recs.append(Recommendation(
            title="Spend the loyalty budget on Champions and Loyal Customers",
            finding=(f"Champions are {pct(champ['CustomerShare'])} of customers but bring "
                     f"{pct(champ['RevenueShare'])} of revenue; the top 20% of customers bring "
                     f"{pct(top20_share)}."),
            action=("Give the {:,} Champions and {:,} Loyal Customers VIP rewards: volume "
                    "discounts, early access to new ranges, a named account contact.").format(
                        int(champ["Customers"]), int(loyal["Customers"])),
            impact=(f"Keeping just {pct(ASSUMED_REWARD_RETENTION)} more of their "
                    f"{money(reward_rev)} yearly revenue protects about "
                    f"{money(reward_rev * ASSUMED_REWARD_RETENTION)} a year."),
            impact_value=reward_rev * ASSUMED_REWARD_RETENTION, key="reward", short="Loyalty rewards",
        ).add_range())

    # 2. Win back the valuable customers who went quiet
    cant = s.loc["Can't Lose Them"]
    risk = s.loc["At Risk"]
    lapsed_customers = cant["Customers"] + risk["Customers"]
    if lapsed_customers > 0:
        lapsed_yearly = (cant["Revenue"] + risk["Revenue"]) / years
        gain = lapsed_yearly * ASSUMED_WINBACK_RATE
        recs.append(Recommendation(
            title="Put the win-back e-mails on 'Can't Lose Them' first, then 'At Risk'",
            finding=(f"{int(cant['Customers']):,} 'Can't Lose Them' customers averaged "
                     f"{cant['AvgFrequency']:.1f} orders and {money(cant['AvgMonetary'])} each, "
                     f"but their last order was {cant['AvgRecency']:.0f} days ago on average."),
            action=("Personal call + strong offer for 'Can't Lose Them'; a 3-step win-back "
                    f"e-mail series for the {int(risk['Customers']):,} 'At Risk' customers."),
            impact=(f"If {pct(ASSUMED_WINBACK_RATE)} of these {int(lapsed_customers):,} customers "
                    f"return at their old spending level: about {money(gain)} a year."
                    + (f" This is on top of the {pct(natural_winback)} who came back on their own in our "
                       "back-test – measure it with a 10% hold-out group." if natural_winback is not None else "")),
            impact_value=gain, key="winback", short="Win-back e-mails",
        ).add_range())

    # 3. Turn first orders into second orders
    if month1_retention is not None and not np.isnan(month1_retention):
        new = s.loc["New Customers"]
        pot = s.loc["Potential Loyalists"]
        recent = new["Customers"] + pot["Customers"]
        extra_customers = recent * ASSUMED_RETENTION_LIFT
        gain = extra_customers * repeat_customer_yearly
        recs.append(Recommendation(
            title="Fix the second order: onboarding for New Customers and Potential Loyalists",
            finding=(f"Only {pct(month1_retention)} of a new cohort buys again in the following "
                     "month on average – most customers are lost right after the first order."),
            action=(f"Send the {int(recent):,} recent first-time and occasional buyers an onboarding "
                    "series with a second-order incentive within 30 days."),
            impact=(f"Turning {ASSUMED_RETENTION_LIFT * 100:.0f} more in every 100 of them into repeat "
                    f"customers = about {extra_customers:,.0f} customers x {money(repeat_customer_yearly)} "
                    f"(median yearly spend of a repeat customer) = {money(gain)} a year."),
            impact_value=gain, key="retention", short="Second-order onboarding",
        ).add_range())

    # 4. Plan for the autumn peak
    if len(monthly) >= 3:
        season = peak_season(monthly, data_end)
        recs.append(Recommendation(
            title=f"Launch campaigns in August-September, before the {season['peak_month_name']} peak",
            finding=(f"{season['peak_month_name']} is the busiest month "
                     f"({season['peak_vs_avg']:.1f}x an average month); September-November bring "
                     f"{pct(season['sep_nov_share'])} of revenue."),
            action=("Send the loyalty and win-back campaigns in late August/September so wholesalers "
                    "order their Christmas stock from you, and build stock before October."),
            impact=(f"Each year September-November is worth {money(season['sep_nov_yearly'])}; "
                    f"a {pct(ASSUMED_PEAK_LIFT)} lift from earlier campaigns = "
                    f"{money(season['sep_nov_yearly'] * ASSUMED_PEAK_LIFT)} a year."),
            impact_value=season["sep_nov_yearly"] * ASSUMED_PEAK_LIFT, key="peak", short="Earlier autumn campaigns",
        ).add_range())

    # 5. Cross-sell products that are bought together
    if bundles:
        recs.append(Recommendation(
            title="Bundle products that are bought together",
            finding=(f"{bundles['confidence']:.0%} of orders with '{bundles['a']}' also contain "
                     f"'{bundles['b']}' ({bundles['lift']:.1f}x more often than chance); "
                     f"{bundles['n_pairs']} strong pairs like this exist."),
            action="Show 'frequently bought together' bundles in the shop and in every campaign e-mail.",
            impact=(f"If {pct(ASSUMED_CROSS_SELL_UPTAKE)} of the orders that contain only one product of "
                    f"these {bundles['n_pairs']} pairs add the other: about "
                    f"{money(bundles['extra_revenue'] / years)} a year."),
            impact_value=bundles["extra_revenue"] / years, key="bundle", short="Product bundles",
        ).add_range())
    return recs


def bundle_opportunity(pairs: pd.DataFrame, tx: pd.DataFrame, n_pairs: int = 20,
                       min_together: int = 100) -> dict | None:
    """Cross-sell value of the strongest product pairs (confidence >= 30%, lift >= 3).

    For each pair: orders with A but not B x uptake x average order-line value of B.
    """
    if pairs.empty:
        return None
    strong = pairs[(pairs["Together"] >= min_together) & (pairs["ConfidenceAtoB"] >= 0.3)
                   & (pairs["Lift"] >= 3)]
    strong = strong.sort_values("Together", ascending=False).head(n_pairs)
    if strong.empty:
        return None
    line_value = tx.groupby("StockCode", observed=True)["Revenue"].mean()
    line_value.index = line_value.index.astype(str)
    a_only = strong["InvoicesA"] - strong["Together"]
    extra = (a_only * ASSUMED_CROSS_SELL_UPTAKE * strong["CodeB"].map(line_value).fillna(0)).sum()
    best = strong.sort_values("ConfidenceAtoB", ascending=False).iloc[0]
    return {
        "a": nice_name(best["ProductA"]), "b": nice_name(best["ProductB"]),
        "confidence": float(best["ConfidenceAtoB"]), "lift": float(best["Lift"]),
        "n_pairs": int(len(strong)), "extra_revenue": float(extra),
    }


def nice_name(product: str) -> str:
    """'POPPY'S PLAYHOUSE BEDROOM' -> "Poppy's Playhouse Bedroom" (str.title would give Poppy'S)."""
    return string.capwords(str(product).lower())


# ---------------------------------------------------------------------------
# Budget planner: "one budget for loyalty rewards and win-back e-mails"
# ---------------------------------------------------------------------------
def plan_budget(seg_summary: pd.DataFrame, years: float, budget: float,
                cost: dict[str, float], uplift: dict[str, float]) -> pd.DataFrame:
    """Rank segments by expected return per pound and fund them until the budget runs out.

    expected revenue per customer = yearly revenue per customer x uplift of the action
    cost per customer             = cost of the action (reward, e-mail series, ...)
    Segments whose action is "Let go" get no paid budget.
    """
    rows = []
    for seg in SEGMENTS:
        r = seg_summary.loc[seg]
        action = SEGMENT_ACTION[seg]
        customers = int(r["Customers"])
        if customers == 0:
            continue
        yearly_per_customer = r["Revenue"] / customers / years
        unit_cost = cost.get(action, 0.0)
        unit_gain = yearly_per_customer * uplift.get(action, 0.0)
        rows.append({
            "Segment": seg, "Action": action, "Customers": customers,
            "Yearly revenue per customer": yearly_per_customer,
            "Cost per customer": unit_cost,
            "Expected gain per customer": unit_gain,
            "Return per £1": unit_gain / unit_cost if unit_cost > 0 else 0.0,
        })
    plan = pd.DataFrame(rows)
    if plan.empty:
        return plan
    plan = plan.sort_values("Return per £1", ascending=False).reset_index(drop=True)

    remaining = budget
    funded, spend = [], []
    for _, r in plan.iterrows():
        if r["Action"] == "Let go" or r["Cost per customer"] <= 0 or r["Return per £1"] <= 0:
            funded.append(0)
            spend.append(0.0)
            continue
        affordable = int(remaining // r["Cost per customer"])
        n = min(r["Customers"], max(affordable, 0))
        funded.append(n)
        spend.append(n * r["Cost per customer"])
        remaining -= n * r["Cost per customer"]
    plan["Customers funded"] = funded
    plan["Budget"] = spend
    plan["Expected revenue"] = plan["Customers funded"] * plan["Expected gain per customer"]
    return plan
