"""Budget planner (the client's decision) and the AI e-mail drafter (stretch goal)."""
import pandas as pd
import streamlit as st

from core import charts, export, insights, llm
from core.insights import nice_name
from core.config import ACTION_COLOR, SEGMENT_ACTION, SEGMENT_DESCRIPTION, SEGMENT_PLAYBOOK, SEGMENTS
from core.rfm import segment_summary
from ui import components as ui
from ui import state

f = state.current_filters()
rfm = state.rfm_table(f)

ui.page_header(
    "Budget plan & AI e-mail",
    "Turn the groups into a plan: split **one budget** between loyalty rewards and win-back e-mails, "
    "download the customer lists, and draft the e-mail.",
    "Who deserves the loyalty rewards, who the win-back e-mails, and what do we say to them?",
    step="Step 4 · Take action",
)
ui.filter_note(f.label)
if rfm.empty:
    ui.empty_state("No customers match these filters.")
    st.stop()

summary = segment_summary(rfm)
years = insights.years_between(f.start, min(f.end, state.data_end()))

# =============================================================================
# 1. Budget planner
# =============================================================================
st.subheader("1 · Split the budget")
with st.container(border=True, key="card_campaign_1"):
    st.markdown("**Planning assumptions** – change them to match your own costs and past campaign results.")
    a1, a2, a3, a4 = st.columns(4)
    budget = a1.number_input("Total budget (£)", min_value=1_000, max_value=1_000_000, value=30_000,
                             step=1_000, key="bp_budget")
    cost_reward = a2.number_input("Reward cost per customer (£)", 1.0, 500.0, 25.0, 1.0, key="bp_cr",
                                  help="Gift, discount or perk for one loyal customer per year.")
    cost_win = a3.number_input("Win-back cost per customer (£)", 0.5, 200.0, 8.0, 0.5, key="bp_cw",
                               help="E-mail series plus the voucher value that is actually redeemed.")
    with a4:
        fund_nurture = st.toggle("Also fund nurture e-mails", value=False, key="bp_nurture",
                                 help="The brief's budget is for loyalty rewards and win-back e-mails. "
                                      "Nurture e-mails are usually automated; switch on to let them compete "
                                      "for the same budget.")
        cost_nur = st.number_input("Nurture cost per customer (£)", 0.1, 50.0, 1.0, 0.1, key="bp_cn",
                                   disabled=not fund_nurture)
    b1, b2, b3, _ = st.columns(4)
    up_reward = b1.slider("Reward: extra yearly revenue kept", 0, 20, 5, format="%d%%", key="bp_ur",
                          help="Share of a rewarded customer's yearly revenue that would otherwise be lost.") / 100
    up_win = b2.slider("Win back: customers who return", 0, 40, 10, format="%d%%", key="bp_uw",
                       help="Share of contacted lapsed customers who come back at their old spending level.") / 100
    up_nur = b3.slider("Nurture: revenue uplift", 0, 20, 3, format="%d%%", key="bp_un",
                       disabled=not fund_nurture) / 100

cost = {"Reward": cost_reward, "Win back": cost_win, "Nurture": cost_nur if fund_nurture else 0.0, "Let go": 0.0}
uplift = {"Reward": up_reward, "Win back": up_win, "Nurture": up_nur if fund_nurture else 0.0, "Let go": 0.0}
plan = insights.plan_budget(summary, years, budget, cost, uplift)

spent = plan["Budget"].sum()
gain = plan["Expected revenue"].sum()
reached = int(plan["Customers funded"].sum())
reward_spend = plan.loc[plan["Action"] == "Reward", "Budget"].sum()
win_spend = plan.loc[plan["Action"] == "Win back", "Budget"].sum()
if spent > 0:
    _first = plan[plan["Budget"] > 0].iloc[0]
    ui.in_short([
        f"With **{ui.fmt_money(budget)}**, the plan reaches **{reached:,}** customers and should bring about "
        f"**{ui.fmt_money(gain)}** extra revenue a year (£{gain / spent:,.2f} back per £1).",
        f"First in line is **{_first['Segment']}** (highest return per £1); Lost customers get no paid budget.",
        "Change the costs and uplifts above to your own numbers, then download the lists as Excel.",
    ], title="The plan in short")
ui.kpi_row([
    {"label": "Budget used", "value": ui.fmt_money(spent), "delta": f"of {ui.fmt_money(budget)}",
     "delta_color": "off"},
    {"label": "Customers reached", "value": f"{reached:,}"},
    {"label": "Extra revenue / year", "value": ui.fmt_money(gain),
     "help": "Expected extra yearly revenue under the assumptions above."},
    {"label": "Return per £1", "value": f"£{gain / spent:,.2f}" if spent else "–"},
    {"label": "Reward vs win-back", "value": f"{reward_spend / spent * 100:.0f} / {win_spend / spent * 100:.0f}"
     if spent else "–", "delta": "% of the budget",
     "help": "Share of the spent budget going to loyalty rewards vs win-back e-mails."},
])

c1, c2 = st.columns([1, 1.3])
with c1:
    if spent > 0:
        first = plan[plan["Budget"] > 0].iloc[0]
        ui.chart(charts.budget_chart(plan),
                 f"Funded in order of return per £1: {first['Segment']} first "
                 f"(£{first['Return per £1']:.2f} back per £1). 'Lost' gets no paid budget.",
                 key="budget")
    else:
        ui.empty_state("No segment returns more than it costs with these assumptions.")
with c2:
    st.markdown("#### How the plan is built")
    st.markdown(
        "1. **Expected gain per customer** = yearly revenue per customer × the uplift of the segment's action.\n"
        "2. **Return per £1** = expected gain ÷ cost per customer.\n"
        "3. Segments are funded from the highest return per £1 down until the budget runs out.\n"
        "4. Nurture and Let go segments get no paid budget (unless nurture is switched on above)."
    )
    st.caption("These are planning assumptions, not measured campaign results – run an A/B test "
               "(hold back 10% of each segment) to measure the real uplift.")
    assumptions = {
        "Total budget": f"£{budget:,.0f}",
        "Reward cost per customer": f"£{cost_reward:,.2f}",
        "Win-back cost per customer": f"£{cost_win:,.2f}",
        "Nurture cost per customer": f"£{cost_nur:,.2f}" if fund_nurture else "not funded",
        "Reward: extra yearly revenue kept": f"{up_reward:.0%}",
        "Win back: customers who return": f"{up_win:.0%}",
        "Nurture: revenue uplift": f"{up_nur:.0%}" if fund_nurture else "not funded",
        "Note": "Planning assumptions, not measured results. Keep a 10% hold-out group in each list.",
    }
    # Built only when the button is clicked (about a second), not on every slider move
    st.download_button("Download the campaign pack (Excel)", type="primary",
                       data=lambda: export.campaign_workbook(rfm, plan, assumptions, f.label),
                       file_name="campaign_pack.xlsx", icon=":material/table_view:", on_click="ignore",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                       help="One workbook: the plan and assumptions, then one sheet per action with the customer "
                            "list (best first) and an 'In budget' flag for the customers this budget can pay for.")
    st.download_button("Download the plan (CSV)", data=ui.to_csv_bytes(plan), file_name="budget_plan.csv",
                       mime="text/csv", icon=":material/download:", on_click="ignore")

st.markdown("#### The plan")
show = pd.DataFrame({
    "Segment": plan["Segment"],
    "Action": plan["Action"],
    "Funded": plan["Customers funded"],
    "Customers": plan["Customers"],
    "Yearly": plan["Yearly revenue per customer"].round(0).astype(int),
    "Cost": plan["Cost per customer"],
    "Return": plan["Return per £1"],
    "Budget": plan["Budget"].round(0).astype(int),
    "Extra": plan["Expected revenue"].round(0).astype(int),
})
st.dataframe(show, hide_index=True, width="stretch", column_config={
    "Funded": st.column_config.NumberColumn("Customers funded", format="localized"),
    "Customers": st.column_config.NumberColumn("In segment", format="localized"),
    "Yearly": st.column_config.NumberColumn("Yearly £ per customer", format="localized"),
    "Cost": st.column_config.NumberColumn("Cost per customer (£)", format="%.2f"),
    "Return": st.column_config.NumberColumn("£ back per £1", format="%.2f"),
    "Budget": st.column_config.NumberColumn("Budget (£)", format="localized"),
    "Extra": st.column_config.NumberColumn("Extra £ per year", format="localized"),
})

# =============================================================================
# 2. AI e-mail drafter
# =============================================================================
st.subheader("2 · Draft the e-mail with AI")
st.markdown("Claude writes a first draft from **our numbers only** (shown below). A person checks and "
            "edits it before anything is sent.")

col_a, col_b = st.columns([1, 1.3])
with col_a:
    # "Draft marketing e-mail with AI" on Customer groups pre-selects the segment through session state.
    seg = st.selectbox("Segment", SEGMENTS, key="em_seg",
                       **({} if "em_seg" in st.session_state else {"index": SEGMENTS.index("Can't Lose Them")}))
    st.markdown(f"{ui.segment_badge(seg)} · action **{SEGMENT_ACTION[seg]}**  \n"
                f"{SEGMENT_DESCRIPTION[seg]}", unsafe_allow_html=True)
    default_offer = {"Reward": "Free delivery on every order for the next 3 months",
                     "Win back": "15% off your next order with code WELCOME15",
                     "Nurture": "10% off your second order", "Let go": ""}[SEGMENT_ACTION[seg]]
    offer = st.text_input("Offer to include (leave empty for none)", value=default_offer, key=f"em_offer_{seg}")
    tone = st.segmented_control("Tone", ["Friendly", "Professional", "Urgent"], default="Friendly",
                                key="em_tone", required=True) or "Friendly"
    language = st.selectbox("Language", ["English", "Uzbek", "Korean", "Russian", "German", "French"],
                            key="em_lang")
    session_key = st.text_input("Anthropic API key (optional, kept only for this session)", type="password",
                                key="em_key", help="Or set ANTHROPIC_API_KEY in the environment / "
                                                   ".streamlit/secrets.toml (see README).")
    api_key = llm.resolve_api_key(session_key)
    if api_key:
        st.caption(f":material/check_circle: API key found · model `{llm.MODEL}`")
    else:
        st.caption(":material/info: No API key – the button gives a template e-mail built from the same numbers.")

# Facts about the chosen segment that go into the prompt
members = rfm[rfm["Segment"].astype(str) == seg]
tx_seg = state.filtered_transactions(f, include_guests=False)
tx_seg = tx_seg[tx_seg["CustomerID"].isin(members.index)]
top_products = (tx_seg.groupby("Description", observed=True)["Revenue"].sum()
                .sort_values(ascending=False).head(5).index.astype(str).tolist())
goal = {"Reward": "thank them and keep them loyal", "Win back": "bring them back to order again",
        "Nurture": "encourage the next order", "Let go": "low-cost reminder that we exist"}[SEGMENT_ACTION[seg]]
stats = {
    "segment": seg, "description": SEGMENT_DESCRIPTION[seg], "goal": goal, "action": SEGMENT_ACTION[seg],
    "customers": len(members),
    "median_recency": float(members["Recency"].median()) if len(members) else 0.0,
    "median_frequency": float(members["Frequency"].median()) if len(members) else 0.0,
    "avg_order_value": float(members["Monetary"].sum() / max(members["Frequency"].sum(), 1)),
    "main_country": members["Country"].mode().iloc[0] if len(members) else "United Kingdom",
    "top_products": [nice_name(p) for p in top_products],
}
brief = llm.build_brief(stats, offer, tone, language)

with col_b:
    with st.expander("What we send to Claude (the brief)", icon=":material/description:"):
        st.code(brief, language="text")
        st.caption("System prompt: write one e-mail, use only these facts, no invented numbers or offers.")
    if len(members) == 0:
        ui.empty_state("This segment has no customers in the current filters.")
    elif st.button("Draft the e-mail", type="primary", icon=":material/auto_awesome:", key="em_go"):
        st.session_state.pop("email_text", None)
        just_streamed = False
        if api_key:
            try:
                with st.container(border=True, key="card_campaign_2"):
                    text = st.write_stream(llm.stream_email(brief, api_key))
                st.session_state["email_text"] = text
                just_streamed = True
                st.session_state["email_source"] = f"Claude ({llm.MODEL})"
            except Exception as exc:          # show a clear message instead of a stack trace
                st.error(llm.friendly_error(exc), icon=":material/error:")
                st.session_state["email_text"] = llm.template_email(stats, offer, tone)
                st.session_state["email_source"] = "template (API call failed)"
        else:
            st.session_state["email_text"] = llm.template_email(stats, offer, tone)
            st.session_state["email_source"] = "template (no API key)"
        st.session_state["email_segment"] = seg
        st.session_state["email_streamed_now"] = just_streamed
    else:
        st.session_state["email_streamed_now"] = False

    if st.session_state.get("email_text") and st.session_state.get("email_segment") == seg:
        # A draft that was streamed in this run is already on screen; otherwise show the saved one.
        if not st.session_state.get("email_streamed_now"):
            with st.container(border=True, key="card_campaign_3"):
                st.markdown(st.session_state["email_text"])
        st.caption(f"Source: {st.session_state['email_source']}. Check every fact and offer before sending.")
        st.download_button("Download the draft (.md)", data=st.session_state["email_text"].encode("utf-8"),
                           file_name=f"email_{seg.lower().replace(' ', '_').replace(chr(39), '')}.md",
                           mime="text/markdown", icon=":material/download:", on_click="ignore")
    elif len(members):
        with st.container(border=True, key="card_campaign_4"):
            st.markdown(":material/mail: **The draft appears here.**")
            st.caption(f"One e-mail for the {len(members):,} *{seg}* customers, written from the brief above. "
                       "Change the offer, tone or language on the left, then click the button.")
