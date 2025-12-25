"""
Dashboard Streamlit - Page Maintenance Prédictive
"""
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from datetime import datetime

def render_maintenance(twin, maintenance_engine):
    """Rendu de la page Maintenance Prédictive"""
    
    st.header("🔧 Maintenance Prédictive IA")
    
    st.info("""
    🤖 **Maintenance prédictive alimentée par Machine Learning**
    
    Le système analyse en continu les capteurs (température, vibration, pression) 
    pour prédire les pannes avant qu'elles ne surviennent.
    """)
    
    # Obtenir prédictions pour toutes les machines
    predictions = []
    for machine in twin.machines.values():
        pred = maintenance_engine.predict_failure_risk(machine)
        predictions.append(pred)
    
    # Trier par risque
    predictions.sort(key=lambda x: x["risk_score"], reverse=True)
    
    # KPIs
    col1, col2, col3, col4 = st.columns(4)
    
    critical = len([p for p in predictions if p["risk_level"] == "critical"])
    high = len([p for p in predictions if p["risk_level"] == "high"])
    medium = len([p for p in predictions if p["risk_level"] == "medium"])
    low = len([p for p in predictions if p["risk_level"] == "low"])
    
    with col1:
        st.metric("🔴 Critique", critical)
    with col2:
        st.metric("🟠 Élevé", high)
    with col3:
        st.metric("🟡 Moyen", medium)
    with col4:
        st.metric("🟢 Faible", low)
    
    st.markdown("---")
    
    # Vue d'ensemble des risques
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("📊 Matrice de Risque")
        
        # Créer DataFrame pour graphique
        risk_data = []
        for pred in predictions:
            risk_data.append({
                "Machine": pred["machine_name"][:20],
                "Risque": pred["risk_score"],
                "Niveau": pred["risk_level"],
                "Santé": pred["factors"]["health_score"],
                "Température": pred["factors"]["temperature_c"]
            })
        
        df = pd.DataFrame(risk_data)
        
        # Scatter plot risque vs santé
        fig = px.scatter(
            df,
            x="Santé",
            y="Risque",
            color="Niveau",
            size="Risque",
            hover_name="Machine",
            color_discrete_map={
                "critical": "red",
                "high": "orange",
                "medium": "yellow",
                "low": "green"
            },
            title="Risque vs Santé Machine"
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("⚠️ Top 5 Risques")
        
        for i, pred in enumerate(predictions[:5]):
            level_color = {
                "critical": "🔴",
                "high": "🟠",
                "medium": "🟡",
                "low": "🟢"
            }.get(pred["risk_level"], "⚪")
            
            with st.expander(f"{level_color} {pred['machine_name'][:25]} - {pred['risk_score']:.0f}%"):
                st.markdown(f"""
                **Niveau:** {pred['risk_level'].upper()}
                
                **MTBF estimé:** {pred['estimated_mtbf']}
                
                **Action:** {pred['recommended_action']}
                
                **Facteurs:**
                - Santé: {pred['factors']['health_score']:.1f}%
                - Temp: {pred['factors']['temperature_c']:.1f}°C
                - Vibration: {pred['factors']['vibration_mm_s']:.2f} mm/s
                - Jours depuis maint: {pred['factors']['days_since_maintenance']}
                """)
    
    st.markdown("---")
    
    # Planning de maintenance
    st.subheader("📅 Planning Maintenance Optimisé")
    
    machines_list = list(twin.machines.values())
    schedule = maintenance_engine.plan_maintenance_schedule(machines_list, horizon_days=30)
    
    if schedule:
        schedule_data = []
        for item in schedule:
            priority_icon = {
                "urgent": "🔴",
                "planned": "🟡",
                "preventive": "🟢"
            }.get(item["priority"], "⚪")
            
            schedule_data.append({
                "Machine": item["machine_name"],
                "Date": item["scheduled_date"],
                "Priorité": f"{priority_icon} {item['priority'].upper()}",
                "Type": item["type"],
                "Durée (h)": item["estimated_duration_hours"],
                "Risque": f"{item['risk_score']:.0f}%"
            })
        
        df_schedule = pd.DataFrame(schedule_data)
        st.dataframe(df_schedule, use_container_width=True, hide_index=True)
        
        # Timeline Gantt
        if len(schedule) > 0:
            gantt_data = []
            for item in schedule[:10]:
                gantt_data.append({
                    "Machine": item["machine_name"][:20],
                    "Start": item["scheduled_date"],
                    "Finish": item["scheduled_date"],
                    "Priority": item["priority"]
                })
            
            df_gantt = pd.DataFrame(gantt_data)
            df_gantt["Start"] = pd.to_datetime(df_gantt["Start"])
            df_gantt["Finish"] = pd.to_datetime(df_gantt["Finish"]) + pd.Timedelta(hours=4)
            
            fig = px.timeline(
                df_gantt,
                x_start="Start",
                x_end="Finish",
                y="Machine",
                color="Priority",
                color_discrete_map={
                    "urgent": "red",
                    "planned": "orange",
                    "preventive": "green"
                },
                title="Timeline Maintenance"
            )
            fig.update_layout(height=300)
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.success("✅ Aucune maintenance planifiée nécessaire pour les 30 prochains jours")
    
    st.markdown("---")
    
    # Analyse détaillée d'une machine
    st.subheader("🔍 Analyse Détaillée")
    
    selected_machine = st.selectbox(
        "Sélectionner une machine",
        [m.machine_id for m in twin.machines.values()],
        format_func=lambda x: f"{x} - {twin.machines[x].name}"
    )
    
    if selected_machine:
        machine = twin.machines[selected_machine]
        pred = maintenance_engine.predict_failure_risk(machine)
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Jauge de risque
            fig = go.Figure(go.Indicator(
                mode="gauge+number+delta",
                value=pred["risk_score"],
                domain={'x': [0, 1], 'y': [0, 1]},
                title={'text': f"Risque de Panne - {machine.name}"},
                delta={'reference': 50},
                gauge={
                    'axis': {'range': [0, 100]},
                    'bar': {'color': "darkred"},
                    'steps': [
                        {'range': [0, 40], 'color': "lightgreen"},
                        {'range': [40, 60], 'color': "yellow"},
                        {'range': [60, 80], 'color': "orange"},
                        {'range': [80, 100], 'color': "red"}
                    ],
                    'threshold': {
                        'line': {'color': "black", 'width': 4},
                        'thickness': 0.75,
                        'value': 70
                    }
                }
            ))
            fig.update_layout(height=300)
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.markdown(f"""
            ### Diagnostic
            
            **Niveau de risque:** {pred['risk_level'].upper()}
            
            **MTBF estimé:** {pred['estimated_mtbf']}
            
            **Action recommandée:**
            > {pred['recommended_action']}
            
            ### Recommandations
            """)
            
            for rec in pred.get("recommendations", []):
                st.markdown(f"- {rec}")
