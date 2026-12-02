"""K-means clustering - the required method - compared with the rule-based segments."""
import pandas as pd
import streamlit as st

from core import charts
from core.config import SEGMENT_ACTION
from ui import components as ui
from ui import state

f = state.current_filters()
rfm = state.rfm_table(f)

ui.page_header(
    "Algorithm check (K-means)",
    "Our groups come from rules we wrote. Here an algorithm, **K-means**, groups the same customers on its "
    "own. If it finds similar groups, the rules are not just our opinion.",
    "Required method: K-means on the scaled R, F and M values, k from the elbow method, compared with "
    "the rules",
    step="Step 3 · Check the groups",
)
ui.filter_note(f.label)
if len(rfm) < 50:
    ui.empty_state("Too few customers for clustering. Widen the filters (at least 50 customers).")
    st.stop()

elbow = state.elbow_result(f.start, f.end, f.countries)
_k = st.session_state.get("k_pick", elbow["recommended"])
_res = state.cluster_result(f.start, f.end, f.countries, _k)
ui.in_short([
    f"The algorithm's best number of groups is **{elbow['recommended']}** – the same as our four marketing "
    "actions.",
    f"**{_res['comparison']['agreement']:.0%}** of customers get the same action from the algorithm as from "
    "our rules.",
    f"The groups are stable: **{_res['stability']['same_cluster_share']:.0%}** of customers the model never "
    "saw land in the same group.",
])
ui.how_calculated(
    "- **Inputs:** Recency, Frequency and Monetary. They are very skewed (a few wholesalers spend 100× the "
    "median), so each is `log(1 + x)`-transformed and scaled with `StandardScaler` so the three count equally.\n"
    "- **Choosing k:** *inertia* (total distance of customers to their group centre) for k = 1…10; the "
    "*elbow* is where adding groups stops helping. The *silhouette score* (−1 to 1, higher = better "
    "separated) breaks the tie.\n"
    "- **Comparison with the rules:** each cluster takes the action most of its customers get from the rules; "
    "*agreement* = share of customers whose own action matches. The *adjusted Rand index* (0 = chance, "
    "1 = identical) compares the two groupings.\n"
    "- **Stability (train/test idea):** fit on 80% of customers, assign the other 20%, and compare with the "
    "model fitted on everyone."
)
st.subheader("1 · Choose the number of clusters")
c1, c2 = st.columns(2)
k = st.session_state.get("k_pick", elbow["recommended"])
with c1:
    ui.chart(charts.elbow_chart(elbow["elbow"], k),
             f"The curve bends around k = {elbow['knee']}–{elbow['knee'] + 1}: after that each extra "
             "cluster removes much less spread.",
             key="elbow")
with c2:
    e = elbow["elbow"].set_index("k")["Silhouette"]
    ui.chart(charts.silhouette_chart(elbow["elbow"], k),
             f"Between those two, k = {elbow['recommended']} has the higher silhouette "
             f"({e.get(elbow['recommended'], float('nan')):.2f}), so it is our default; k = 2 scores "
             "higher still but is too coarse to act on.",
             key="silhouette")

k = st.slider("Number of clusters (k)", 2, 8, elbow["recommended"], key="k_pick",
              help=f"Elbow point: {elbow['knee']}. Recommended (elbow + silhouette): {elbow['recommended']}.")
res = state.cluster_result(f.start, f.end, f.countries, k)
prof = res["profiles"]
comp = res["comparison"]
stab = res["stability"]

ui.kpi_row([
    {"label": "Clusters (k)", "value": f"{k}",
     "delta": "recommended" if k == elbow["recommended"] else f"recommended: {elbow['recommended']}",
     "delta_color": "off"},
    {"label": "Silhouette score", "value": f"{res['silhouette']:.2f}",
     "help": "From -1 to 1. Above 0.25 = clusters are reasonably separated."},
    {"label": "Action agreement", "value": f"{comp['agreement']:.0%}",
     "help": "Each cluster is labelled with the action most of its members get from the rules; "
             "this is the share of customers whose own action matches their cluster's action."},
    {"label": "Adjusted Rand index", "value": f"{comp['ari']:.2f}",
     "help": "Agreement between the two groupings corrected for chance: 0 = random, 1 = identical."},
    {"label": "Stability (unseen 20%)", "value": f"{stab['same_cluster_share']:.0%}",
     "help": "Model trained on 80% of customers; the other 20% are assigned to the nearest centre and "
             "compared with the full model (train/test check)."},
])
st.caption(
    f"**In plain words:** the clusters are stable – a model trained on 80% of customers puts "
    f"{stab['same_cluster_share']:.0%} of the {stab['test_customers']:,} unseen customers in the same "
    f"cluster as the full model. For {comp['agreement']:.0%} of customers, K-means and our rules "
    "recommend the same marketing action."
)

st.subheader("2 · What each cluster looks like")
ui.chart(charts.cluster_profile(prof),
         f"Cluster C1 ({prof.loc[1, 'Name']}) is {prof.loc[1, 'CustomerShare']:.0%} of customers but "
         f"{prof.loc[1, 'RevenueShare']:.0%} of revenue: last order ~{prof.loc[1, 'Recency']:.0f} days ago, "
         f"{prof.loc[1, 'Frequency']:.0f} orders, £{prof.loc[1, 'Monetary']:,.0f} spend (medians).",
         key="profile")
ui.chart(charts.cluster_facets(res["rfm"], prof),
         "Clusters split mainly along recency (left vs right) and spend (up vs down) – the same two "
         "dimensions our rule grid uses.",
         key="facets")

st.subheader("3 · Do clusters and segments agree?")
ui.chart(charts.segment_cluster_sankey(res["rfm"], prof),
         "Thick straight flows = agreement (e.g. Champions → the VIP cluster); flows that fan out "
         "show segments K-means splits differently.",
         key="sankey")
present = comp["crosstab"].loc[:, comp["crosstab"].sum(axis=0) > 0]
biggest_share = (present / present.sum(axis=0)).max().sort_values()      # per segment: share in its main cluster
ui.chart(charts.crosstab_heatmap(comp["crosstab"], prof),
         f"Read down a column: {biggest_share.index[-1]} customers land almost entirely in one cluster "
         f"({biggest_share.iloc[-1]:.0%}); {biggest_share.index[0]} and {biggest_share.index[1]} are the most "
         f"split (only {biggest_share.iloc[0]:.0%} and {biggest_share.iloc[1]:.0%} in their main cluster).",
         key="crosstab")

dis = comp["disagreements"]
action_of_cluster = comp["cluster_action"]
agree_lines = []
for c in prof.index:
    members = comp["crosstab"].loc[c]
    main_seg = members.idxmax()
    agree_lines.append(f"- **C{c} · {prof.loc[c, 'Name']}** ({int(prof.loc[c, 'Customers']):,} customers) → "
                       f"mostly *{main_seg}*; cluster action: **{action_of_cluster[c]}**")
cA, cB = st.columns(2)
with cA:
    st.markdown("#### Where they agree")
    st.markdown("\n".join(agree_lines))
with cB:
    st.markdown("#### Where they disagree (biggest groups)")
    if dis.empty:
        st.markdown("No disagreements at this k.")
    else:
        lines = []
        for _, r in dis.head(4).iterrows():
            lines.append(f"- **{int(r['Customers']):,}** customers from **{r['Segment']}** (rules: *{r['SegmentAction']}*) "
                         f"sit in **C{r['Cluster']} · {r['ClusterName']}** (cluster action: *{r['ClusterAction']}*)")
        st.markdown("\n".join(lines))
        example = ""
        at_risk_let_go = (dis["Segment"].astype(str) == "At Risk") & (dis["ClusterAction"] == "Let go")
        if at_risk_let_go.any():
            example = (f" For example, {int(dis.loc[at_risk_let_go, 'Customers'].sum()):,} At Risk customers "
                       "with low spend are grouped with the lapsed low-value customers.")
        st.markdown(
            "**Why:** the rules cut at fixed score boundaries (quintiles), while K-means draws "
            "boundaries where the data is naturally thin, so customers close to a rule boundary can "
            "end up in a neighbouring group." + example
        )
st.info(
    "**What we do with it:** the rules stay our operational segments (easy to explain and "
    "stable month to month), and K-means is the check. Where they disagree we use K-means to "
    "**prioritise inside a segment** – e.g. send the costly win-back offer first to the At Risk "
    "customers that K-means groups with the lapsed *high-value* cluster.",
    icon=":material/verified:",
)

table = prof.reset_index().assign(Monetary=lambda d: d["Monetary"].round(0).astype(int))[["Cluster", "Name", "Customers", "CustomerShare", "RevenueShare",
                            "Recency", "Frequency", "Monetary"]]
table["Rule-based action of most members"] = table["Cluster"].map(action_of_cluster)
ui.table_view(table, "Cluster profile table", hide_index=True,
              column_config={"CustomerShare": st.column_config.NumberColumn("Customer share", format="percent"),
                             "RevenueShare": st.column_config.NumberColumn("Revenue share", format="percent"),
                             "Recency": st.column_config.NumberColumn("Median days since last order", format="%.0f"),
                             "Frequency": st.column_config.NumberColumn("Median orders", format="%.0f"),
                             "Monetary": st.column_config.NumberColumn("Median spend (£)", format="localized")})
export = res["rfm"].reset_index()
export["Segment"] = export["Segment"].astype(str)
export["ClusterName"] = export["Cluster"].map(prof["Name"])
st.download_button("Download customers with segment and cluster (CSV)", data=ui.to_csv_bytes(export),
                   file_name=f"customers_kmeans_k{k}.csv", mime="text/csv", icon=":material/download:",
                   on_click="ignore")
