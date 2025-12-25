"""
Streamlit Page - Jumeau Numérique (Twin)
Contrôles de simulation et vue détaillée
"""
import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime


def _kpi_block(twin):
    kpis = twin.calculate_kpis()
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("OEE", f"{kpis['oee']}%")
    with c2:
        st.metric("TRS", f"{kpis['trs']}%")
    with c3:
        st.metric("Machines", f"{kpis['machines_running']}/{kpis['machines_total']}")
    with c4:
        st.metric("Alertes critiques", kpis['active_alerts'])


def _zones_table(twin):
    zone_rows = []
    for z in twin.zones.values():
        machines = [m for m in twin.machines.values() if m.zone_id == z.zone_id]
        zone_rows.append({
            "Zone": z.name,
            "ATEX": "Oui" if z.is_atex else "Non",
            "Machines": len(machines),
            "En marche": sum(1 for m in machines if m.status.value == "running"),
        })
    st.dataframe(pd.DataFrame(zone_rows), use_container_width=True, hide_index=True)


def _machine_selector(twin):
    ids = [m.machine_id for m in twin.machines.values()]
    return st.selectbox("Machine", ids, index=0)


def _machine_panel(twin):
    st.subheader("Détail machine")
    mid = _machine_selector(twin)
    detail = twin.get_machine_detail(mid)
    if detail:
        c1, c2 = st.columns(2)
        with c1:
            st.json(detail["machine"])
        with c2:
            st.json({"zone": detail["zone"], "sensors": detail["sensors"][:5]})
        if detail["recent_alerts"]:
            st.warning(f"Alertes récentes: {len(detail['recent_alerts'])}")
    else:
        st.info("Aucune donnée pour cette machine")


def _scenario_runner(twin):
    with st.expander("🎬 Lancer un scénario de simulation", expanded=False):
        scenario = st.selectbox("Scénario", ["normal", "peak", "failure", "maintenance"])
        duration = st.slider("Durée (heures)", 1, 72, 24)
        if st.button("Exécuter la simulation", use_container_width=True):
            results = twin.run_simulation_scenario(scenario, duration)
            if results:
                df = pd.DataFrame([{
                    "time": r["time"],
                    "oee": r["kpis"]["oee"],
                    "machines_running": r["kpis"]["machines_running"],
                    "alerts": r["alerts"],
                } for r in results])
                df["time"] = pd.to_datetime(df["time"]).dt.strftime("%H:%M")
                st.plotly_chart(px.line(df, x="time", y=["oee", "machines_running", "alerts"], markers=True), use_container_width=True)
            else:
                st.info("Aucun résultat retourné.")


def render_twin(twin):
    st.header("🧪 Jumeau Numérique - Simulation")

    _kpi_block(twin)

    st.markdown("---")
    c1, c2 = st.columns([2, 1])
    with c1:
        st.subheader("Zones et statut")
        _zones_table(twin)
    with c2:
        st.subheader("Tick simulation")
        delta = st.slider("Delta secondes", 1, 60, 1)
        if st.button("Mettre à jour", use_container_width=True):
            twin.update_simulation(delta)
            st.success(f"Simulation avancée de {delta}s")

    st.markdown("---")
    _machine_panel(twin)

    st.markdown("---")
    _scenario_runner(twin)
