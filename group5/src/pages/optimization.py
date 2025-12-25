"""
Dashboard Streamlit - Page Optimisation
"""
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from datetime import datetime

def render_optimization(twin, tco_calculator, scheduler, energy_optimizer):
    """Rendu de la page Optimisation"""
    
    st.header("📊 Optimisation Coûts / Délais / Énergie")
    
    tab1, tab2, tab3 = st.tabs(["💰 TCO", "📅 Ordonnancement", "⚡ Énergie"])
    
    # ============================================
    # Tab TCO
    # ============================================
    with tab1:
        st.subheader("Calcul TCO (Total Cost of Ownership)")
        
        st.info("""
        Le TCO inclut tous les coûts sur la durée de vie d'une machine:
        acquisition, énergie, maintenance, indisponibilité.
        """)
        
        # Sélectionner machine
        selected_machine = st.selectbox(
            "Sélectionner une machine",
            [m.machine_id for m in twin.machines.values()],
            format_func=lambda x: f"{x} - {twin.machines[x].name}"
        )
        
        col1, col2 = st.columns(2)
        
        with col1:
            acquisition_cost = st.number_input(
                "Coût acquisition (€)",
                min_value=0,
                value=100000,
                step=10000
            )
            
            usage_hours = st.number_input(
                "Heures/an",
                min_value=0,
                value=6000,
                step=500
            )
        
        with col2:
            maintenance_cost = st.number_input(
                "Maintenance/an (€)",
                min_value=0,
                value=5000,
                step=500
            )
            
            lifetime = st.slider(
                "Durée de vie (ans)",
                min_value=1,
                max_value=20,
                value=10
            )
        
        if st.button("Calculer TCO", type="primary"):
            machine = twin.machines[selected_machine]
            
            result = tco_calculator.calculate_tco(
                machine,
                usage_hours,
                maintenance_cost,
                acquisition_cost
            )
            
            # Afficher résultats
            col1, col2 = st.columns(2)
            
            with col1:
                st.metric(
                    "TCO Total",
                    f"{result['tco_total']:,.0f} €"
                )
                st.metric(
                    "TCO / an",
                    f"{result['tco_per_year']:,.0f} €"
                )
            
            with col2:
                # Pie chart breakdown
                breakdown = result["breakdown"]
                fig = px.pie(
                    values=list(breakdown.values()),
                    names=list(breakdown.keys()),
                    title="Répartition TCO",
                    color_discrete_sequence=px.colors.qualitative.Set3
                )
                st.plotly_chart(fig, use_container_width=True)
            
            # Détail
            with st.expander("Voir détail"):
                st.json(result)
    
    # ============================================
    # Tab Ordonnancement
    # ============================================
    with tab2:
        st.subheader("Ordonnancement IA")
        
        st.info("""
        Optimisation de l'affectation des ordres aux machines.
        Objectifs: minimiser temps, coût ou énergie.
        """)
        
        # Créer ordres fictifs pour démo
        col1, col2 = st.columns(2)
        
        with col1:
            n_orders = st.slider("Nombre d'ordres", 1, 10, 5)
            objective = st.selectbox(
                "Objectif d'optimisation",
                ["time", "cost", "energy"],
                format_func=lambda x: {"time": "⏱️ Minimiser temps", "cost": "💰 Minimiser coût", "energy": "⚡ Minimiser énergie"}[x]
            )
        
        with col2:
            st.markdown("""
            **Ordres à planifier:**
            """)
            for i in range(n_orders):
                st.text(f"• Ordre-{i+1:03d}: {100*(i+1)} pièces")
        
        if st.button("🚀 Optimiser Planning", type="primary"):
            from models.orders import ProductionOrder, MaterialSpec, ProcessSpec
            
            # Créer ordres
            orders = []
            for i in range(n_orders):
                order = ProductionOrder(
                    order_id=f"ORD-{i+1:03d}",
                    customer=f"Client-{i+1}",
                    product_name=f"Produit-{i+1}",
                    product_code=f"P{i+1:03d}",
                    quantity=100 * (i + 1),
                    due_date=datetime.now(),
                    priority=(i % 3) + 1,
                    material_spec=MaterialSpec(material_code="PP", quantity_kg=50),
                    process_spec=ProcessSpec(process_code="INJ")
                )
                orders.append(order)
            
            with st.spinner("Optimisation en cours..."):
                result = scheduler.optimize_schedule(orders, twin.machines, objective)
            
            if result["status"] == "Optimal":
                st.success(f"✅ Solution optimale trouvée!")
                
                # Métriques
                metrics = result["metrics"]
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric("Temps total", f"{metrics['total_time_hours']:.1f}h")
                with col2:
                    st.metric("Énergie", f"{metrics['total_energy_kwh']:.0f} kWh")
                with col3:
                    st.metric("Coût", f"{metrics['total_cost_eur']:.2f} €")
                
                # Tableau planning
                st.subheader("📋 Planning Optimisé")
                
                schedule_data = []
                for item in result["schedule"]:
                    schedule_data.append({
                        "Ordre": item["order_id"],
                        "Produit": item["product"],
                        "Quantité": item["quantity"],
                        "Machine": item["machine_name"],
                        "Durée (h)": item["duration_hours"],
                        "Énergie (kWh)": item["energy_kwh"]
                    })
                
                df = pd.DataFrame(schedule_data)
                st.dataframe(df, use_container_width=True, hide_index=True)
                
                # Gantt chart
                gantt_data = []
                for item in result["schedule"]:
                    gantt_data.append({
                        "Order": item["order_id"],
                        "Machine": item["machine_name"][:15],
                        "Start": item["start_time"],
                        "Finish": item["end_time"]
                    })
                
                df_gantt = pd.DataFrame(gantt_data)
                df_gantt["Start"] = pd.to_datetime(df_gantt["Start"])
                df_gantt["Finish"] = pd.to_datetime(df_gantt["Finish"])
                
                fig = px.timeline(
                    df_gantt,
                    x_start="Start",
                    x_end="Finish",
                    y="Machine",
                    color="Order",
                    title="Diagramme de Gantt"
                )
                fig.update_layout(height=300)
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.error(f"❌ Pas de solution: {result['status']}")
    
    # ============================================
    # Tab Énergie
    # ============================================
    with tab3:
        st.subheader("Analyse Énergétique")
        
        analysis = energy_optimizer.analyze_consumption(twin.machines)
        
        # KPIs
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Puissance totale", f"{analysis['total_power_kw']:.0f} kW")
        with col2:
            st.metric("Énergie/jour", f"{analysis['total_energy_kwh']:.0f} kWh")
        with col3:
            st.metric("Coût/jour", f"{analysis['total_cost_eur']:.2f} €")
        with col4:
            st.metric("Machines actives", analysis["machines_running"])
        
        st.markdown("---")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Top consommateurs
            st.subheader("🔝 Top Consommateurs")
            
            top_data = []
            for item in analysis["top_consumers"]:
                top_data.append({
                    "Machine": item["machine"],
                    "Puissance (kW)": item["power_kw"]
                })
            
            df = pd.DataFrame(top_data)
            
            fig = px.bar(
                df,
                x="Machine",
                y="Puissance (kW)",
                color="Puissance (kW)",
                color_continuous_scale="Reds"
            )
            fig.update_layout(height=300)
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Par zone
            st.subheader("📍 Par Zone")
            
            zone_data = []
            for zone_id, data in analysis["zone_breakdown"].items():
                zone_name = twin.zones[zone_id].name if zone_id in twin.zones else zone_id
                zone_data.append({
                    "Zone": zone_name[:20],
                    "Puissance (kW)": data["power_kw"]
                })
            
            if zone_data:
                df = pd.DataFrame(zone_data)
                fig = px.pie(
                    df,
                    values="Puissance (kW)",
                    names="Zone",
                    title="Répartition par zone"
                )
                fig.update_layout(height=300)
                st.plotly_chart(fig, use_container_width=True)
        
        # Recommandations
        st.subheader("💡 Recommandations")
        
        for rec in analysis.get("recommendations", []):
            st.info(rec)
