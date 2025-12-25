"""
Dashboard Streamlit - Page Machines
"""
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

def render_machines(twin):
    """Rendu de la page Machines"""
    
    st.header("🏭 Parc Machines - ALLO MAISON")
    
    # Filtres
    col1, col2, col3 = st.columns(3)
    
    with col1:
        zone_filter = st.selectbox(
            "Zone",
            ["Toutes"] + [z.name for z in twin.zones.values()]
        )
    
    with col2:
        status_filter = st.selectbox(
            "Statut",
            ["Tous", "running", "idle", "maintenance", "error"]
        )
    
    with col3:
        process_filter = st.selectbox(
            "Process",
            ["Tous", "INJ", "EXT", "THF", "PNT", "RCY", "UTG"]
        )
    
    # Filtrer machines
    machines = list(twin.machines.values())
    
    if zone_filter != "Toutes":
        zone_id = next((z.zone_id for z in twin.zones.values() if z.name == zone_filter), None)
        if zone_id:
            machines = [m for m in machines if m.zone_id == zone_id]
    
    if status_filter != "Tous":
        machines = [m for m in machines if m.status.value == status_filter]
    
    if process_filter != "Tous":
        machines = [m for m in machines if m.process_type == process_filter]
    
    # Stats rapides
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total filtré", len(machines))
    with col2:
        running = sum(1 for m in machines if m.status.value == "running")
        st.metric("En marche", running)
    with col3:
        avg_health = sum(m.health_score for m in machines) / len(machines) if machines else 0
        st.metric("Santé moyenne", f"{avg_health:.1f}%")
    with col4:
        total_energy = sum(m.energy_consumption for m in machines)
        st.metric("Énergie totale", f"{total_energy:.0f} kW")
    
    st.markdown("---")
    
    # Tableau des machines
    machine_data = []
    for m in machines:
        zone_name = twin.zones[m.zone_id].name if m.zone_id in twin.zones else m.zone_id
        
        # Icône statut
        status_icon = {
            "running": "🟢",
            "idle": "🟡",
            "maintenance": "🔧",
            "error": "🔴",
            "setup": "⚙️"
        }.get(m.status.value, "❓")
        
        # Icône santé
        if m.health_score >= 80:
            health_icon = "💚"
        elif m.health_score >= 60:
            health_icon = "💛"
        else:
            health_icon = "❤️"
        
        machine_data.append({
            "ID": m.machine_id,
            "Nom": m.name,
            "Zone": zone_name[:25],
            "Process": m.process_type,
            "Statut": f"{status_icon} {m.status.value}",
            "Santé": f"{health_icon} {m.health_score:.1f}%",
            "Temp °C": f"{m.temperature:.1f}",
            "Vibration": f"{m.vibration:.2f}",
            "Énergie kW": f"{m.energy_consumption:.1f}",
            "Production": m.production_count
        })
    
    df = pd.DataFrame(machine_data)
    
    # Afficher avec sélection
    st.dataframe(df, use_container_width=True, hide_index=True, height=400)
    
    # Détail machine sélectionnée
    st.markdown("---")
    st.subheader("🔍 Détail Machine")
    
    selected_machine_id = st.selectbox(
        "Sélectionner une machine",
        [m.machine_id for m in machines],
        format_func=lambda x: f"{x} - {twin.machines[x].name}"
    )
    
    if selected_machine_id:
        machine = twin.machines[selected_machine_id]
        
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.markdown(f"""
            ### {machine.name}
            
            **ID:** `{machine.machine_id}`
            
            **Zone:** {twin.zones[machine.zone_id].name}
            
            **Process:** {machine.process_type}
            
            **Statut:** {machine.status.value.upper()}
            
            **Tonnage:** {machine.tonnage or 'N/A'} T
            
            **Dernière maintenance:** {machine.last_maintenance.strftime('%Y-%m-%d')}
            
            **Heures de fonctionnement:** {machine.uptime_hours:.0f}h
            """)
            
            if st.button("🔧 Planifier maintenance"):
                st.success("Maintenance planifiée!")
            
            if machine.status.value == "error":
                if st.button("🔄 Redémarrer"):
                    st.info("Redémarrage en cours...")
        
        with col2:
            # Graphiques temps réel
            fig = go.Figure()
            
            # Jauge de santé
            fig.add_trace(go.Indicator(
                mode="gauge+number+delta",
                value=machine.health_score,
                domain={'x': [0, 0.5], 'y': [0.5, 1]},
                title={'text': "Santé"},
                delta={'reference': 100},
                gauge={
                    'axis': {'range': [0, 100]},
                    'bar': {'color': "darkblue"},
                    'steps': [
                        {'range': [0, 50], 'color': "red"},
                        {'range': [50, 75], 'color': "yellow"},
                        {'range': [75, 100], 'color': "green"}
                    ],
                    'threshold': {
                        'line': {'color': "red", 'width': 4},
                        'thickness': 0.75,
                        'value': 70
                    }
                }
            ))
            
            # Jauge température
            fig.add_trace(go.Indicator(
                mode="gauge+number",
                value=machine.temperature,
                domain={'x': [0.5, 1], 'y': [0.5, 1]},
                title={'text': "Température °C"},
                gauge={
                    'axis': {'range': [20, 120]},
                    'bar': {'color': "orange"},
                    'steps': [
                        {'range': [20, 60], 'color': "lightgreen"},
                        {'range': [60, 80], 'color': "yellow"},
                        {'range': [80, 120], 'color': "red"}
                    ]
                }
            ))
            
            # Jauge vibration
            fig.add_trace(go.Indicator(
                mode="gauge+number",
                value=machine.vibration,
                domain={'x': [0, 0.5], 'y': [0, 0.5]},
                title={'text': "Vibration mm/s"},
                gauge={
                    'axis': {'range': [0, 15]},
                    'bar': {'color': "purple"},
                    'steps': [
                        {'range': [0, 5], 'color': "lightgreen"},
                        {'range': [5, 8], 'color': "yellow"},
                        {'range': [8, 15], 'color': "red"}
                    ]
                }
            ))
            
            # Jauge énergie
            fig.add_trace(go.Indicator(
                mode="gauge+number",
                value=machine.energy_consumption,
                domain={'x': [0.5, 1], 'y': [0, 0.5]},
                title={'text': "Énergie kW"},
                gauge={
                    'axis': {'range': [0, 150]},
                    'bar': {'color': "blue"}
                }
            ))
            
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
