"""Project-wide settings: file paths, segment rules and the colour system.

Everything that more than one module needs lives here, so a change (for example
a new colour) is made in one place only.
"""
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[2]          # project root folder
DATA_DIR = ROOT / "data"
RAW_XLSX = DATA_DIR / "raw" / "online_retail_II.xlsx"
CLEAN_PARQUET = DATA_DIR / "processed" / "transactions_clean.parquet"
CLEANING_LOG_CSV = DATA_DIR / "processed" / "cleaning_log.csv"

# ---------------------------------------------------------------------------
# Business settings
# ---------------------------------------------------------------------------
HOME_COUNTRY = "United Kingdom"

# ---------------------------------------------------------------------------
# RFM segments
# ---------------------------------------------------------------------------
# A customer gets an R score (1-5) and an FM score (1-5, the rounded average of
# the F and M scores). This grid turns the two scores into a segment name.
# Rows are R = 5 (bought very recently) down to R = 1 (long ago);
# columns are FM = 1 (buys rarely, spends little) up to FM = 5 (buys often, spends most).
# The grid is monotonic: moving up or right never gives a "worse" segment.
SEGMENT_GRID = {
    5: ["New Customers", "Potential Loyalists", "Potential Loyalists", "Champions", "Champions"],
    4: ["New Customers", "Potential Loyalists", "Potential Loyalists", "Loyal Customers", "Champions"],
    3: ["Need Attention", "Need Attention", "Need Attention", "Loyal Customers", "Loyal Customers"],
    2: ["Lost", "At Risk", "At Risk", "Can't Lose Them", "Can't Lose Them"],
    1: ["Lost", "Lost", "At Risk", "Can't Lose Them", "Can't Lose Them"],
}

# Fixed display order (best to worst) - used by every chart and table.
SEGMENTS = [
    "Champions",
    "Loyal Customers",
    "Potential Loyalists",
    "New Customers",
    "Need Attention",
    "At Risk",
    "Can't Lose Them",
    "Lost",
]

# What the marketing manager should do with each segment.
# "Reward"  -> loyalty-reward budget
# "Win back"-> win-back e-mail budget
# "Nurture" -> cheap automated e-mails (onboarding, cross-sell)
# "Let go"  -> no paid budget
SEGMENT_ACTION = {
    "Champions": "Reward",
    "Loyal Customers": "Reward",
    "Potential Loyalists": "Nurture",
    "New Customers": "Nurture",
    "Need Attention": "Nurture",
    "At Risk": "Win back",
    "Can't Lose Them": "Win back",
    "Lost": "Let go",
}

SEGMENT_DESCRIPTION = {
    "Champions": "Bought very recently, buy often and spend the most.",
    "Loyal Customers": "Buy often and spend well, but their last order was a little longer ago.",
    "Potential Loyalists": "Recent customers with average frequency and spend - can become loyal.",
    "New Customers": "Bought recently for the first time (or very few times).",
    "Need Attention": "Middle recency, low-to-average value - starting to slip away.",
    "At Risk": "Used to buy and spend reasonably, but have not ordered for a long time.",
    "Can't Lose Them": "Used to buy often and spend the most, but have gone quiet.",
    "Lost": "Long time since the last order, few orders and low spend.",
}

SEGMENT_PLAYBOOK = {
    "Champions": "VIP loyalty rewards, early access to new ranges, ask for reviews and referrals.",
    "Loyal Customers": "Loyalty points and tiered volume discounts; upsell premium ranges.",
    "Potential Loyalists": "Invite to the loyalty programme; personalised product recommendations.",
    "New Customers": "Onboarding e-mail series and a second-order incentive within 30 days.",
    "Need Attention": "Time-limited offer on their favourite categories to restart buying.",
    "At Risk": "Win-back e-mail series with a moderate discount; ask what went wrong.",
    "Can't Lose Them": "Personal call from the account manager and a strong win-back offer.",
    "Lost": "Low-cost automated reactivation only; do not spend the paid budget here.",
}

ACTIONS = ["Reward", "Nurture", "Win back", "Let go"]

# Short names for small chart cells
SEGMENT_SHORT = {
    "Champions": "Champions",
    "Loyal Customers": "Loyal",
    "Potential Loyalists": "Potential",
    "New Customers": "New",
    "Need Attention": "Attention",
    "At Risk": "At Risk",
    "Can't Lose Them": "Can't Lose",
    "Lost": "Lost",
}

# ---------------------------------------------------------------------------
# Colour system (validated palette; see README "Design notes")
# ---------------------------------------------------------------------------
# Categorical slots in their fixed, colour-blind-checked order.
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]

# Action groups use the first three slots (they pass the all-pairs colour-blind
# check, so they are safe even in scatter plots) plus a muted grey for "Let go".
ACTION_COLOR = {
    "Reward": SERIES[0],     # blue
    "Win back": SERIES[1],   # orange
    "Nurture": SERIES[2],    # aqua
    "Let go": "#a8a69f",     # muted grey = de-emphasised on purpose
}
SEGMENT_COLOR = {seg: ACTION_COLOR[SEGMENT_ACTION[seg]] for seg in SEGMENTS}

# One-hue sequential ramp (light -> dark) for heatmaps and maps.
BLUE_RAMP = ["#eef4fc", "#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]

# Neutral ink and chrome.
INK = "#0b0b0b"
INK_2 = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
AXIS = "#c3c2b7"
HIGHLIGHT = SERIES[0]
DIMMED = "#d6d4ce"
