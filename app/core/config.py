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

# The budget each action uses, and what marketing does (shown on the Overview and Customer groups pages).
ACTION_BUDGET = {"Reward": "Loyalty budget", "Win back": "Win-back budget", "Nurture": "Low-cost e-mails",
                 "Let go": "No paid budget"}
ACTION_TODO = {
    "Reward": "VIP perks, volume discounts and early access to new ranges.",
    "Win back": "A personal call for Can't Lose Them, then a win-back e-mail series with an offer for At Risk.",
    "Nurture": "Automated onboarding and a second-order offer within 30 days.",
    "Let go": "Free automated reminders only – almost none of them come back.",
}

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
# Categorical slots in a fixed order. The first three are the action colours; they differ
# in lightness as well as hue (dark green, mid terracotta, light gold), so they stay apart
# for colour-blind readers too.
SERIES = ["#24583F", "#C8553D", "#D9A441", "#4F7CA8", "#8E6C8A", "#3E8E7E", "#B07D48", "#6F6A60"]

ACTION_COLOR = {
    "Reward": SERIES[0],     # forest green  - protect and reward
    "Win back": SERIES[1],   # terracotta    - act now
    "Nurture": SERIES[2],    # gold          - grow
    "Let go": "#A8A196",     # warm grey     - de-emphasised on purpose
}
SEGMENT_COLOR = {seg: ACTION_COLOR[SEGMENT_ACTION[seg]] for seg in SEGMENTS}

# One-hue sequential ramp (light -> dark green) for heatmaps and maps.
RAMP = ["#F3F0E4", "#DDE9D6", "#BBD7B9", "#8FBE95", "#5F9F70", "#3B7F55", "#245E40", "#143F2B"]
BLUE_RAMP = RAMP          # old name, kept so existing imports keep working

# Neutral ink and chrome (warm, to sit on the paper background).
INK = "#1B1F1C"
INK_2 = "#55584F"
MUTED = "#8A877D"
GRID = "#E8E2D5"
AXIS = "#CFC8B8"
HIGHLIGHT = SERIES[0]
DIMMED = "#DAD4C7"
CARD = "#FFFDF9"
