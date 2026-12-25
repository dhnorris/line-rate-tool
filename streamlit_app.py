"""Line-Rate Diagnosis Tool: the dashboard. Written by Claude.

Run it with:  streamlit run streamlit_app.py
"""

import plotly.graph_objects as go
import streamlit as st

from line_sim.dashboard_data import (
    DEFAULT_DAYS, MAX_DAYS, cached_compare, cached_diagnosis, cached_line,
    cached_results, scenario_names,
)

st.set_page_config(page_title="Line-Rate Diagnosis Tool", layout="wide")

BLUE, GRAY, ORANGE, RED, GREEN = "#2f6fdf", "#b8bec8", "#f08c2e", "#d94a4a", "#2e9e5b"
STATE_COLORS = {
    "working": (BLUE, "Working"),
    "starved_upstream": (GRAY, "Starved (waiting on the station before)"),
    "starved_parts": (ORANGE, "Starved for parts (empty shelf)"),
    "blocked": (RED, "Blocked (next rack full)"),
}
SCENARIO_LABELS = {
    "baseline": "Baseline: slow drilling + late foundry",
    "bottleneck_driven": "Test line: bottleneck problem only",
    "supplier_driven": "Test line: supplier problem only",
}

# ---------- sidebar: settings ----------
with st.sidebar:
    st.header("Settings")
    names = scenario_names()
    scenario = st.selectbox("Line scenario", names, format_func=lambda n: SCENARIO_LABELS.get(n, n))
    n_days = st.slider("Days to simulate", 50, MAX_DAYS, DEFAULT_DAYS, step=10,
                       help="250 days = one working year (single shift, Mon–Fri, minus holidays).")
    seed = st.number_input("Random seed", min_value=1, max_value=9999, value=1, step=1,
                           help="Same seed = same results every time.")
    st.caption("All data is simulated. Station times are estimates, not published figures.")

# ---------- header ----------
st.title("Why is the turbine blade line missing rate?")
st.markdown(
    "A simulated **HPT turbine blade finishing cell** needs **40 blades per day**. "
    "This tool finds out *why* it falls short (a slow station, or late parts from a supplier), "
    "and tests fixes for each. **Simulated data.**"
)

line = cached_line(scenario)
with st.spinner("Simulating..."):
    results = cached_results(scenario, n_days, int(seed))
    diag = cached_diagnosis(scenario, n_days, int(seed))

tab1, tab2, tab3 = st.tabs(["1. Line & takt", "2. Diagnosis", "3. What-if fixes"])

# ---------- 1. Line & takt ----------
with tab1:
    st.subheader("Can each station keep up with demand?")
    st.markdown(
        f"**Takt time = {line['takt']:.0f} min.** To make {line['demand']} blades in an 8-hour shift, "
        f"one blade must finish every {line['takt']:.0f} minutes. Any station slower than that "
        "can't keep up, even on a perfect day."
    )
    loads = line["loads"]
    colors = [RED if over else BLUE for over in loads.over_takt]
    fig = go.Figure(go.Bar(
        x=loads.station, y=loads.mean_min, marker_color=colors,
        text=[f"{m:g} min<br>{p:.0f}% of takt" for m, p in zip(loads.mean_min, loads.pct_of_takt)],
        textposition="outside", hovertemplate="%{x}: %{y} min<extra></extra>",
    ))
    fig.add_hline(y=line["takt"], line_dash="dash", line_color="black",
                  annotation_text=f"Takt {line['takt']:.0f} min", annotation_position="top left")
    fig.update_layout(yaxis_title="Average minutes per blade", height=430,
                      yaxis_range=[0, max(loads.mean_min.max(), line["takt"]) * 1.3],
                      margin=dict(t=30, b=10))
    st.plotly_chart(fig)
    over = loads[loads.over_takt]
    if len(over):
        st.error(f"**{', '.join(over.station)}** is over takt: the bottleneck.")
    else:
        st.success("No station is over takt on average.")

# ---------- 2. Diagnosis ----------
with tab2:
    summary, split = results["summary"], diag["split"]
    st.subheader("How far off are we, and why?")
    c1, c2, c3 = st.columns(3)
    c1.metric("Average blades per day", f"{summary['mean_units']:.1f}", border=True)
    c2.metric("Days that hit 40", f"{summary['pct_days_on_target']:.0f}%", border=True)
    c3.metric("Gap to target", f"{max(0, split['gap_units']):.1f} blades/day", border=True)

    st.markdown("#### How each station spent its shift")
    st.caption("The bottleneck is the station that's almost never waiting. "
               "Stations before it get blocked; stations after it get starved.")
    bd = results["breakdown"]
    fig = go.Figure()
    for state, (color, label) in STATE_COLORS.items():
        fig.add_trace(go.Bar(y=bd.station, x=bd[state], name=label, orientation="h",
                             marker_color=color,
                             hovertemplate="%{y}: %{x:.0f}% of shift<extra>" + label + "</extra>"))
    fig.update_layout(barmode="stack", height=380, xaxis_title="% of shift", xaxis_range=[0, 100],
                      yaxis=dict(autorange="reversed"), legend=dict(orientation="h", y=-0.25),
                      margin=dict(t=10, b=10))
    st.plotly_chart(fig)

    st.markdown("#### Which problem costs more blades?")
    st.caption("Re-run the same days with one problem magically removed, and count the blades that come back.")
    fig = go.Figure(go.Bar(
        x=[split["bottleneck"], split["material"]],
        y=["Fix the bottleneck only", "Fix the supplier only"], orientation="h",
        marker_color=[RED, ORANGE],
        text=[f"+{split['bottleneck']:.1f} blades/day", f"+{split['material']:.1f} blades/day"],
        textposition="outside",
    ))
    fig.update_layout(height=220, xaxis_title="Blades per day recovered",
                      xaxis_range=[0, max(split["bottleneck"], split["material"], 1) * 1.35],
                      yaxis=dict(autorange="reversed"), margin=dict(t=10, b=10))
    st.plotly_chart(fig)
    cause = "the bottleneck station" if diag["cause"] == "bottleneck" else "late supplier deliveries"
    st.info(f"**Main cause: {cause}.**")

# ---------- 3. What-if fixes ----------
with tab3:
    st.subheader("What should we fix?")
    st.markdown(
        "- **Rebalance:** move work off the slowest station onto its less-busy neighbor, "
        "until it's at 90% of takt.\n"
        "- **Parts buffer:** keep extra castings on the shelf at the start of each shift."
    )
    extra = st.slider("Extra castings in the parts buffer", 0, 30, 15, step=5)
    with st.spinner("Testing fixes..."):
        df = cached_compare(scenario, n_days, int(seed), extra)
    labels = {"none": "No fix", "rebalance": "Rebalance", "parts buffer": "Parts buffer",
              "both": "Both"}
    fig = go.Figure(go.Bar(
        x=[labels[i] for i in df.index], y=df.pct_days_on_target,
        marker_color=[GRAY, BLUE, ORANGE, GREEN],
        text=[f"{p:.0f}% of days<br>{m:.1f} blades/day" for p, m in zip(df.pct_days_on_target, df.mean_units)],
        textposition="outside",
    ))
    fig.update_layout(yaxis_title="% of days that hit 40 blades", yaxis_range=[0, 115], height=420,
                      margin=dict(t=10, b=10))
    st.plotly_chart(fig)
    st.dataframe(
        df.rename(index=labels).rename(columns={"mean_units": "Avg blades/day",
                                                 "pct_days_on_target": "% days on target"}).round(1)
    )
