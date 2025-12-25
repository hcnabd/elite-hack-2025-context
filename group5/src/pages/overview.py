"""
Dashboard Streamlit - Page d'accueil et Vue d'ensemble
CERVEAU DIGITAL ALLO MAISON 5.0
"""
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
from datetime import datetime

def render_overview(twin, kpis):
    """Rendu de la page Vue d'ensemble"""
    
    st.header("🎛️ Vue d'ensemble - Usine ALLO MAISON")
    
    # KPIs principaux
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric(
            "OEE",
            f"{kpis['oee']}%",
            delta=f"+{(kpis['oee'] - 80):.1f}%" if kpis['oee'] > 80 else f"{(kpis['oee'] - 80):.1f}%"
        )
    
    with col2:
        st.metric(
            "TRS",
            f"{kpis['trs']}%",
            help="Taux de Rendement Synthétique"
        )
    
    with col3:
        st.metric(
            "Machines",
            f"{kpis['machines_running']}/{kpis['machines_total']}",
            delta=f"{kpis['availability']}% dispo"
        )
    
    with col4:
        st.metric(
            "Production",
            f"{kpis['total_production']:,}",
            help="Unités produites"
        )
    
    with col5:
        st.metric(
            "Énergie",
            f"{kpis['total_energy_kw']:.0f} kW",
            delta="-5%" if kpis['total_energy_kw'] < 400 else "+3%"
        )
    
    # Alertes critiques
    if kpis['active_alerts'] > 0:
        st.error(f"🚨 {kpis['active_alerts']} alerte(s) critique(s) active(s)")
    
    st.markdown("---")
    
    # Layout principal
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("🏭 État des Zones")
        
        # Données zones
        zone_data = []
        for zone in twin.zones.values():
            machines_in_zone = [m for m in twin.machines.values() if m.zone_id == zone.zone_id]
            running = sum(1 for m in machines_in_zone if m.status.value == "running")
            
            zone_data.append({
                "Zone": zone.name,
                "Machines": len(machines_in_zone),
                "En marche": running,
                "ATEX": "⚠️ Oui" if zone.is_atex else "Non",
                "Statut": "🟢" if running > 0 else "🔴"
            })
        
        df_zones = pd.DataFrame(zone_data)
        st.dataframe(df_zones, use_container_width=True, hide_index=True)
        
        # Graphique OEE par zone
        st.subheader("📊 Performance par Zone")
        
        zone_perf = []
        for zone in twin.zones.values():
            machines_in_zone = [m for m in twin.machines.values() if m.zone_id == zone.zone_id]
            if machines_in_zone:
                avg_health = sum(m.health_score for m in machines_in_zone) / len(machines_in_zone)
                zone_perf.append({
                    "Zone": zone.name[:20],
                    "Santé moyenne": avg_health
                })
        
        if zone_perf:
            df_perf = pd.DataFrame(zone_perf)
            fig = px.bar(
                df_perf, 
                x="Zone", 
                y="Santé moyenne",
                color="Santé moyenne",
                color_continuous_scale=["red", "yellow", "green"],
                range_color=[0, 100]
            )
            fig.update_layout(height=300)
            st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("🤖 Cerveau Digital")
        
        st.info(f"""
        **{twin.simulation_time.strftime('%H:%M:%S')}**
        
        🧠 **Autonomie**: 99%
        
        ✅ Décisions auto: Activé
        
        👤 Validation CEO: Stratégique only
        """)
        
        # Statut système
        st.subheader("📡 Statut Systèmes")
        
        systems = [
            ("MES", "🟢 Connecté"),
            ("APS", "🟢 Actif"),
            ("WMS", "🟢 Sync"),
            ("IoT/MQTT", "🟢 OK"),
            ("Digital Twin", "🟢 Temps réel"),
        ]
        
        for system, status in systems:
            st.text(f"{system}: {status}")
        
        # Dernières alertes
        st.subheader("🔔 Alertes Récentes")
        
        recent_alerts = twin.alerts[-5:] if twin.alerts else []
        if recent_alerts:
            for alert in reversed(recent_alerts):
                severity_icon = "🔴" if alert.severity.value in ["critical", "emergency"] else "🟡"
                st.text(f"{severity_icon} {alert.message[:40]}...")
        else:
            st.success("Aucune alerte")
    
    # Graphique temps réel
    st.markdown("---")
    st.subheader("📈 Monitoring Temps Réel")
    
    # Créer données pour graphique
    machines_list = list(twin.machines.values())[:10]
    
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=("Température (°C)", "Vibration (mm/s)", "Énergie (kW)", "Santé (%)")
    )
    
    machine_names = [m.name[:15] for m in machines_list]
    
    # Température
    temps = [m.temperature for m in machines_list]
    fig.add_trace(
        go.Bar(x=machine_names, y=temps, marker_color='indianred', name="Temp"),
        row=1, col=1
    )
    
    # Vibration
    vibs = [m.vibration for m in machines_list]
    fig.add_trace(
        go.Bar(x=machine_names, y=vibs, marker_color='lightsalmon', name="Vibration"),
        row=1, col=2
    )
    
    # Énergie
    energy = [m.energy_consumption for m in machines_list]
    fig.add_trace(
        go.Bar(x=machine_names, y=energy, marker_color='lightblue', name="Énergie"),
        row=2, col=1
    )
    
    # Santé
    health = [m.health_score for m in machines_list]
    fig.add_trace(
        go.Bar(x=machine_names, y=health, marker_color='lightgreen', name="Santé"),
        row=2, col=2
    )
    
    fig.update_layout(height=500, showlegend=False)
    st.plotly_chart(fig, use_container_width=True)
