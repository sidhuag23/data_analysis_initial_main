"""
SDG 7.2 Energy Transition Intelligence Platform -- Streamlit Frontend.

This is a PURE PRESENTATION LAYER. It performs ZERO analytics itself.
Every number, chart, and table comes from the API Gateway, which routes
to the ETL / Warehouse / Analytics / ML / Prescriptive microservices.

Run:  streamlit run frontend/app.py
"""
import os
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

from api_client import PlatformAPI

# =====================================================================
# PAGE CONFIG + STYLING
# =====================================================================
st.set_page_config(
    page_title="SDG 7.2 Energy Transition Intelligence Platform",
    page_icon="lightning", layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
.main { background-color: #0b1220; color: white; }
section[data-testid="stSidebar"] { background-color: #111827; }
.big-title { font-size: 38px; font-weight: 800; color: white; }
.subtle-text { color: #9ca3af; }
.system-card {
    background-color: #111827; border-radius: 12px; padding: 14px;
    border: 1px solid rgba(255,255,255,0.06); margin-bottom: 10px;
}
.pipeline-box {
    background: linear-gradient(135deg, #1e293b, #0f172a);
    border-radius: 12px; padding: 14px; text-align: center;
    border: 1px solid rgba(255,255,255,0.08); font-weight: 600;
}
.status-good { color: #22c55e; font-weight: 700; }
.status-warning { color: #facc15; font-weight: 700; }
.status-danger { color: #ef4444; font-weight: 700; }
</style>
""", unsafe_allow_html=True)

PLOT_LAYOUT = dict(template="plotly_dark", paper_bgcolor="#0b1220",
                   plot_bgcolor="#0b1220")

# =====================================================================
# API CONNECTION
# =====================================================================
st.sidebar.markdown("## SDG 7.2 Platform")
default_url = os.getenv("GATEWAY_URL", "http://localhost:8000")
api_url = st.sidebar.text_input("API Gateway URL", value=default_url)
api = PlatformAPI(api_url)

# live connection check
status = api.system_status()
if "error" in status:
    st.sidebar.error("Gateway offline -- start the backend")
else:
    st.sidebar.success(f"Connected: {status.get('services_healthy', '?')} services")

st.sidebar.markdown("---")
page = st.sidebar.radio("Navigation", [
    "Executive Overview",
    "Data Pipeline (ETL)",
    "Data Warehouse",
    "Descriptive Analytics",
    "Diagnostic Analytics",
    "Predictive Intelligence (ML)",
    "Model Performance",
    "Prescriptive Engine",
    "System Monitoring",
])


def show_error(resp):
    """Render an API error nicely and stop."""
    st.error(f"API error: {resp.get('detail', resp.get('error'))}")
    st.info("Make sure the backend is running and ETL has been triggered.")
    st.stop()


# =====================================================================
# EXECUTIVE OVERVIEW
# =====================================================================
if page == "Executive Overview":
    st.markdown('<div class="big-title">SDG 7.2 Energy Transition Intelligence Platform</div>',
                unsafe_allow_html=True)
    st.markdown('<div class="subtle-text">Distributed microservices analytics for renewable energy transition diagnostics, forecasting, and decision intelligence.</div>',
                unsafe_allow_html=True)
    st.write("")

    metrics = api.descriptive_metrics()
    if "error" in metrics:
        show_error(metrics)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Renewable Share", f"{metrics['renewable_share_pct']:.1f}%",
              f"{metrics['renewable_share_change']:+.1f}% since 2000")
    c2.metric("Performance Gap Index", f"{metrics['performance_gap_index']:.1f}",
              "capacity vs generation")
    c3.metric("Avg Annual Growth", f"{metrics['avg_annual_growth_pct']:.1f}%")
    c4.metric("SDG 7.2 Status",
              "On Track" if metrics['renewable_share_pct'] > 30 else "Lagging")

    st.write("")
    left, right = st.columns([2, 1])

    with left:
        st.markdown("### Global Energy Transition: Capacity vs Generation")
        iva = api.installed_vs_actual()
        if "error" not in iva:
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=iva["years"], y=iva["capacity_index"],
                                     name="Installed Capacity (index)", mode="lines"))
            fig.add_trace(go.Scatter(x=iva["years"], y=iva["generation_index"],
                                     name="Actual Generation (index)", mode="lines"))
            fig.add_trace(go.Scatter(x=iva["years"], y=iva["gap_index"],
                                     name="Performance Gap", mode="lines",
                                     line=dict(dash="dot")))
            fig.update_layout(**PLOT_LAYOUT, height=420,
                              yaxis_title="Index (2000 = 100)")
            st.plotly_chart(fig, use_container_width=True)

    with right:
        st.markdown("### System Status")
        rules = api.rules()
        if "error" not in rules:
            for r in rules["active_recommendations"][:4]:
                cls = "status-danger" if r["priority"] == "high" else "status-warning"
                st.markdown(
                    f'<div class="system-card">{r["id"]}: '
                    f'<span class="{cls}">{r["priority"].upper()}</span><br>'
                    f'<small>{r["recommendation"][:90]}...</small></div>',
                    unsafe_allow_html=True)


# =====================================================================
# DATA PIPELINE (ETL)
# =====================================================================
elif page == "Data Pipeline (ETL)":
    st.markdown("## Distributed Analytics System Architecture")
    st.info("The Streamlit frontend is an orchestration + visualization layer only. "
            "All heavy computation runs in independent microservices behind the API Gateway.")

    cols = st.columns(7)
    stages = ["Raw CSV Sources", "ETL Service", "Warehouse", "Analytics Engine",
              "ML Layer", "Prescriptive Engine", "Dashboard"]
    for col, stage in zip(cols, stages):
        col.markdown(f'<div class="pipeline-box">{stage}</div>', unsafe_allow_html=True)

    st.write("")
    st.markdown("### ETL Pipeline Control")
    etl = api.etl_status()
    if "error" in etl:
        show_error(etl)

    c1, c2 = st.columns([1, 2])
    with c1:
        if etl.get("warehouse_ready"):
            st.success("Warehouse populated")
        else:
            st.warning("Warehouse empty")
        if st.button("Run ETL Pipeline", type="primary"):
            with st.spinner("Running Extract -> Transform -> Load..."):
                result = api.etl_run()
            if result.get("status") == "success":
                st.success("ETL completed")
                st.json(result["row_counts"])
            else:
                st.error(result)
    with c2:
        st.markdown("**Tables in warehouse:**")
        st.write(etl.get("tables_present", []))


# =====================================================================
# DATA WAREHOUSE
# =====================================================================
elif page == "Data Warehouse":
    st.markdown("## Data Warehouse Layer")
    data = api.warehouse_data(limit=500)
    if "error" in data:
        show_error(data)

    st.markdown(f"### country_panel  ({data['rows']} rows shown)")
    df = pd.DataFrame(data["data"])
    st.dataframe(df, use_container_width=True, height=300)

    stats = api.warehouse_statistics()
    if "error" not in stats:
        st.markdown("### Summary Statistics")
        for tbl, info in stats["statistics"].items():
            with st.expander(f"{tbl} -- {info['row_count']} rows"):
                st.dataframe(pd.DataFrame(info["describe"]))


# =====================================================================
# DESCRIPTIVE ANALYTICS
# =====================================================================
elif page == "Descriptive Analytics":
    st.markdown("## Descriptive Analytics -- What Happened?")

    tab1, tab2, tab3, tab4 = st.tabs([
        "Growth Trends", "Installed vs Actual",
        "Renewable Share", "Regional Comparison"])

    with tab1:
        gt = api.descriptive_trends()
        if "error" not in gt:
            st.metric("Avg Annual Growth", f"{gt['avg_annual_growth_pct']:.2f}%")
            fig = go.Figure()
            fig.add_trace(go.Bar(x=gt["years"], y=gt["growth_rate_pct"],
                                 name="YoY Growth %"))
            fig.add_trace(go.Scatter(x=gt["years"], y=gt["total_generation_gwh"],
                                     name="Total Generation (GWh)", yaxis="y2"))
            fig.update_layout(**PLOT_LAYOUT, height=450,
                              yaxis2=dict(overlaying="y", side="right"))
            st.plotly_chart(fig, use_container_width=True)

    with tab2:
        iva = api.installed_vs_actual()
        if "error" not in iva:
            st.metric("Latest Performance Gap Index", f"{iva['latest_gap']:.1f}")
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=iva["years"], y=iva["capacity_mw"],
                                     name="Installed Capacity (MW)"))
            fig.add_trace(go.Scatter(x=iva["years"], y=iva["generation_gwh"],
                                     name="Actual Generation (GWh)", yaxis="y2"))
            fig.update_layout(**PLOT_LAYOUT, height=450,
                              yaxis2=dict(overlaying="y", side="right"))
            st.plotly_chart(fig, use_container_width=True)

    with tab3:
        rs = api.renewable_share()
        if "error" not in rs:
            c1, c2 = st.columns(2)
            c1.metric("Latest Renewable Share", f"{rs['latest_share_pct']:.2f}%")
            c2.metric("Change Since 2000", f"{rs['change_since_2000_pct']:+.2f}%")
            fig = px.area(x=rs["years"], y=rs["renewable_share_pct"],
                          labels={"x": "Year", "y": "Renewable Share %"})
            fig.update_layout(**PLOT_LAYOUT, height=420)
            st.plotly_chart(fig, use_container_width=True)

    with tab4:
        rc = api.regional(2022)
        if "error" not in rc:
            df = pd.DataFrame({
                "Region": rc["regions"],
                "Total GWh": rc["total_gwh"],
                "Renewable Share %": rc["renewable_share_pct"],
            })
            fig = px.bar(df, x="Region", y="Total GWh", color="Renewable Share %",
                         color_continuous_scale="Viridis")
            fig.update_layout(**PLOT_LAYOUT, height=450)
            st.plotly_chart(fig, use_container_width=True)


# =====================================================================
# DIAGNOSTIC ANALYTICS
# =====================================================================
elif page == "Diagnostic Analytics":
    st.markdown("## Diagnostic Analytics -- Why Did It Happen?")

    tab1, tab2, tab3 = st.tabs([
        "Capacity Factor", "Pearson Correlation", "K-Means Clustering"])

    with tab1:
        cf = api.capacity_factor(2022)
        if "error" not in cf:
            st.markdown(f"**Lowest:** {cf['lowest']['tech']} ({cf['lowest']['value']}%)  |  "
                        f"**Highest:** {cf['highest']['tech']} ({cf['highest']['value']}%)")
            fig = px.bar(x=cf["capacity_factor_pct"], y=cf["technologies"],
                         orientation="h", labels={"x": "Capacity Factor %", "y": ""})
            fig.update_layout(**PLOT_LAYOUT, height=400)
            st.plotly_chart(fig, use_container_width=True)
            st.caption("Capacity factor = actual generation / theoretical max output. "
                       "Solar's low value is the heart of the performance gap.")

    with tab2:
        corr = api.correlation()
        if "error" not in corr:
            st.metric("Substitution Correlation (r)", f"{corr['substitution_r']}")
            st.info(f"Interpretation: {corr['interpretation']}")
            cm = corr["correlation_matrix"]
            fig = px.imshow(cm["values"], x=cm["labels"], y=cm["labels"],
                            text_auto=True, color_continuous_scale="RdBu", zmin=-1, zmax=1)
            fig.update_layout(**PLOT_LAYOUT, height=450)
            st.plotly_chart(fig, use_container_width=True)

    with tab3:
        k = st.slider("Number of clusters (k)", 2, 6, 3)
        km = api.clusters(k=k, year=2022)
        if "error" not in km:
            st.markdown(f"**{km['total_countries']} countries** segmented into {k} archetypes")
            pts = km["points"]
            df = pd.DataFrame({
                "Country": pts["country"],
                "Renewable %": pts["renewable_pct"],
                "Electricity from Renewables %": pts["elec_renewable_pct"],
                "Cluster": [str(c) for c in pts["cluster"]],
            })
            fig = px.scatter(df, x="Renewable %", y="Electricity from Renewables %",
                             color="Cluster", hover_name="Country")
            fig.update_layout(**PLOT_LAYOUT, height=450)
            st.plotly_chart(fig, use_container_width=True)
            for c in km["cluster_profiles"]:
                st.markdown(f"- **Cluster {c['cluster']}** ({c['size']} countries): "
                            f"avg renewable {c['avg_renewable_pct']}%, "
                            f"avg fossil {c['avg_fossil_pct']}% -- "
                            f"e.g. {', '.join(c['sample_countries'][:3])}")


# =====================================================================
# PREDICTIVE INTELLIGENCE (ML)
# =====================================================================
elif page == "Predictive Intelligence (ML)":
    st.markdown("## Predictive Intelligence -- What Is Likely to Happen?")

    tab1, tab2, tab3 = st.tabs([
        "ARIMA Forecast", "Logistic Regression", "Random Forest"])

    with tab1:
        steps = st.slider("Forecast horizon (years)", 3, 10, 5)
        ar = api.arima(steps=steps)
        if "error" not in ar:
            st.markdown(f"**Model:** {ar['model']}  |  "
                        f"**MAPE:** {ar['performance']['MAPE_pct']}%  "
                        f"({ar['performance']['validation']})")
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=ar["history_years"], y=ar["history_values"],
                                     name="Historical", mode="lines"))
            fig.add_trace(go.Scatter(x=ar["forecast_years"], y=ar["forecast_values"],
                                     name="Forecast", mode="lines+markers",
                                     line=dict(dash="dash")))
            fig.update_layout(**PLOT_LAYOUT, height=450,
                              yaxis_title="Renewable Generation (GWh)")
            st.plotly_chart(fig, use_container_width=True)

    with tab2:
        lr = api.logistic()
        if "error" not in lr:
            p = lr["performance"]
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Accuracy", f"{p['accuracy']:.3f}")
            c2.metric("Precision", f"{p['precision']:.3f}")
            c3.metric("Recall", f"{p['recall']:.3f}")
            c4.metric("F1 Score", f"{p['f1_score']:.3f}")
            cm = lr["confusion_matrix"]
            fig = px.imshow(cm["matrix"], x=cm["labels"], y=cm["labels"],
                            text_auto=True, color_continuous_scale="Blues")
            fig.update_layout(**PLOT_LAYOUT, height=380,
                              xaxis_title="Predicted", yaxis_title="Actual")
            st.plotly_chart(fig, use_container_width=True)

    with tab3:
        rf = api.random_forest()
        if "error" not in rf:
            p = rf["performance"]
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Accuracy", f"{p['accuracy']:.3f}")
            c2.metric("Precision", f"{p['precision']:.3f}")
            c3.metric("Recall", f"{p['recall']:.3f}")
            c4.metric("F1 Score", f"{p['f1_score']:.3f}")
            fi = pd.DataFrame(rf["feature_importance"])
            fig = px.bar(fi, x="importance", y="feature", orientation="h")
            fig.update_layout(**PLOT_LAYOUT, height=350)
            st.plotly_chart(fig, use_container_width=True)
            cm = rf["confusion_matrix"]
            fig2 = px.imshow(cm["matrix"], x=cm["labels"], y=cm["labels"],
                             text_auto=True, color_continuous_scale="Greens")
            fig2.update_layout(**PLOT_LAYOUT, height=380,
                               xaxis_title="Predicted", yaxis_title="Actual")
            st.plotly_chart(fig2, use_container_width=True)


# =====================================================================
# MODEL PERFORMANCE  (the presentation-style comparison)
# =====================================================================
elif page == "Model Performance":
    st.markdown("## Model Performance Comparison")
    st.caption("Side-by-side evaluation -- exactly the metrics reported in the project presentation.")

    mc = api.model_comparison()
    if "error" in mc:
        show_error(mc)

    df = pd.DataFrame(mc["comparison"])
    st.dataframe(df, use_container_width=True)

    # grouped bar chart of all metrics
    melt = df.melt(id_vars="model", var_name="metric", value_name="score")
    fig = px.bar(melt, x="metric", y="score", color="model", barmode="group")
    fig.update_layout(**PLOT_LAYOUT, height=420, yaxis_range=[0, 1])
    st.plotly_chart(fig, use_container_width=True)

    st.success(f"Best classifier by F1 score: **{mc['winner']}**")

    # ARIMA performance
    ar = api.arima()
    if "error" not in ar:
        st.markdown("### Time-Series Model")
        st.metric(f"{ar['model']} -- MAPE", f"{ar['performance']['MAPE_pct']}%")


# =====================================================================
# PRESCRIPTIVE ENGINE
# =====================================================================
elif page == "Prescriptive Engine":
    st.markdown("## Prescriptive Engine -- What Should Be Done?")

    tab1, tab2, tab3 = st.tabs([
        "Monte Carlo Simulation", "Rule Engine", "Investment Allocation"])

    with tab1:
        c1, c2 = st.columns(2)
        runs = c1.slider("Simulation runs", 1000, 20000, 5000, step=1000)
        vol = c2.slider("Volatility", 0.05, 0.40, 0.12)
        mc = api.monte_carlo(runs=runs, volatility=vol)
        if "error" not in mc:
            c1, c2, c3 = st.columns(3)
            c1.metric("Expected Value", f"{mc['expected_value']:,.0f} GWh")
            c2.metric("95% CI Low", f"{mc['confidence_interval_95'][0]:,.0f}")
            c3.metric("95% CI High", f"{mc['confidence_interval_95'][1]:,.0f}")
            hist = mc["histogram"]
            centers = [(hist["bin_edges"][i] + hist["bin_edges"][i+1]) / 2
                       for i in range(len(hist["counts"]))]
            fig = px.bar(x=centers, y=hist["counts"],
                         labels={"x": "Renewable Generation (GWh)", "y": "Frequency"})
            fig.update_layout(**PLOT_LAYOUT, height=420)
            st.plotly_chart(fig, use_container_width=True)
            st.caption(f"Value at Risk (5%): {mc['value_at_risk_5pct']:,.0f} GWh")

    with tab2:
        rules = api.rules()
        if "error" not in rules:
            st.markdown(f"**{rules['rules_fired']} of {rules['rules_evaluated']} rules fired**")
            st.json(rules["inputs"])
            for r in rules["all_rules"]:
                icon = "FIRED" if r["fired"] else "inactive"
                box = st.error if r["fired"] and r["priority"] == "high" else (
                    st.warning if r["fired"] else st.info)
                box(f"[{r['id']}] {r['name']} ({icon}) -- {r['condition']}\n\n"
                    f"-> {r['recommendation']}")

    with tab3:
        opt = api.optimization()
        if "error" not in opt:
            alloc = opt["allocation_pct"]
            fig = px.pie(names=list(alloc.keys()), values=list(alloc.values()))
            fig.update_layout(**PLOT_LAYOUT, height=420)
            st.plotly_chart(fig, use_container_width=True)
            st.info(opt["rationale"])


# =====================================================================
# SYSTEM MONITORING
# =====================================================================
elif page == "System Monitoring":
    st.markdown("## System Monitoring")
    status = api.system_status()
    if "error" in status:
        show_error(status)

    st.metric("Services Healthy", status.get("services_healthy", "?"))
    cols = st.columns(len(status.get("services", {})))
    for col, (name, info) in zip(cols, status["services"].items()):
        alive = info.get("status") == "alive"
        col.markdown(
            f'<div class="system-card">{name}<br>'
            f'<span class="{"status-good" if alive else "status-danger"}">'
            f'{"ONLINE" if alive else "OFFLINE"}</span></div>',
            unsafe_allow_html=True)

    st.markdown("### Raw Status Response")
    st.json(status)
