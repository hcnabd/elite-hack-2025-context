"""
Dashboard Streamlit - Page Sécurité
"""
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from datetime import datetime

def render_security(twin, atex_monitor, cyber_monitor):
    """Rendu de la page Sécurité"""
    
    st.header("🔒 Sécurité Industrielle & Cybersécurité")
    
    tab1, tab2, tab3 = st.tabs(["🔥 ATEX", "🛡️ Cybersécurité", "📋 Conformité"])
    
    # ============================================
    # Tab ATEX
    # ============================================
    with tab1:
        st.subheader("Surveillance Zones ATEX")
        
        st.warning("""
        ⚠️ **Zones ATEX** - Atmosphères Explosives
        
        Surveillance continue des zones à risque explosion (solvants, additifs, peinture).
        Arrêt automatique en cas de dépassement des seuils.
        """)
        
        # Enregistrer zones ATEX
        atex_monitor.register_atex_zones(twin.zones)
        
        # Vérifier chaque zone ATEX
        atex_zones = [z for z in twin.zones.values() if z.is_atex]
        
        if not atex_zones:
            st.info("Aucune zone ATEX configurée")
        else:
            col1, col2 = st.columns([2, 1])
            
            with col1:
                # Tableau des zones
                zone_data = []
                for zone in atex_zones:
                    sensors = [s for s in twin.sensors.values() if s.zone_id == zone.zone_id]
                    check = atex_monitor.check_zone(zone, sensors)
                    
                    status_icon = "🟢 SAFE" if check["safe"] else "🔴 VIOLATION"
                    
                    # Trouver valeurs capteurs
                    temp = next((s.value for s in sensors if s.sensor_type == "temperature"), 0)
                    pressure = next((s.value for s in sensors if s.sensor_type == "pressure"), 0)
                    
                    zone_data.append({
                        "Zone": zone.name,
                        "Statut": status_icon,
                        "Température °C": f"{temp:.1f}",
                        "Seuil Temp": f"{atex_monitor.atex_zones[0].zone_id if atex_monitor.atex_zones else 'N/A'}",
                        "Pression bar": f"{pressure:.1f}",
                        "Machines": len(zone.machines)
                    })
                
                df = pd.DataFrame(zone_data)
                st.dataframe(df, use_container_width=True, hide_index=True)
            
            with col2:
                # Jauges temps réel
                for zone in atex_zones[:2]:
                    sensors = [s for s in twin.sensors.values() if s.zone_id == zone.zone_id]
                    temp = next((s.value for s in sensors if s.sensor_type == "temperature"), 45)
                    
                    fig = go.Figure(go.Indicator(
                        mode="gauge+number",
                        value=temp,
                        title={'text': f"{zone.name[:15]}"},
                        gauge={
                            'axis': {'range': [0, 100]},
                            'bar': {'color': "darkred" if temp > 85 else "green"},
                            'threshold': {
                                'line': {'color': "red", 'width': 4},
                                'thickness': 0.75,
                                'value': 85
                            }
                        }
                    ))
                    fig.update_layout(height=200)
                    st.plotly_chart(fig, use_container_width=True)
        
        # Historique violations
        st.subheader("📜 Historique Violations")
        
        violations = atex_monitor.violation_history[-10:]
        if violations:
            for v in reversed(violations):
                st.error(f"⚠️ Zone {v['zone']} - {v['timestamp']}")
        else:
            st.success("✅ Aucune violation récente")
    
    # ============================================
    # Tab Cybersécurité
    # ============================================
    with tab2:
        st.subheader("Centre de Sécurité")
        
        # Rapport
        report = cyber_monitor.get_security_report()
        
        # Status global
        status = report.get("status", "secure")
        if status == "secure":
            st.success("🛡️ **Système SÉCURISÉ** - Aucune menace active")
        else:
            st.error("🚨 **ALERTE SÉCURITÉ** - Menaces détectées")
        
        # KPIs
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Événements (24h)", report.get("total_events", 0))
        with col2:
            st.metric("🔴 Critiques", report.get("by_severity", {}).get("critical", 0))
        with col3:
            st.metric("IPs bloquées", len(report.get("blocked_ips", [])))
        with col4:
            st.metric("Sessions actives", report.get("active_sessions", 0))
        
        st.markdown("---")
        
        # Événements récents
        st.subheader("📋 Événements Récents")
        
        events = cyber_monitor.events[-20:]
        if events:
            event_data = []
            for e in reversed(events):
                severity_icon = {
                    "info": "ℹ️",
                    "warning": "⚠️",
                    "critical": "🔴",
                    "emergency": "🚨"
                }.get(e.severity.value, "❓")
                
                event_data.append({
                    "Heure": e.timestamp.strftime("%H:%M:%S"),
                    "Sévérité": f"{severity_icon} {e.severity.value}",
                    "Type": e.event_type.value,
                    "Cible": e.target_system,
                    "Description": e.description[:50]
                })
            
            df = pd.DataFrame(event_data)
            st.dataframe(df, use_container_width=True, hide_index=True, height=300)
        else:
            st.info("Aucun événement récent")
        
        # IPs bloquées
        if report.get("blocked_ips"):
            st.subheader("🚫 IPs Bloquées")
            for ip in report["blocked_ips"]:
                st.code(ip)
        
        # Actions manuelles
        st.markdown("---")
        st.subheader("🔧 Actions")
        
        col1, col2 = st.columns(2)
        with col1:
            ip_to_block = st.text_input("IP à bloquer")
            if st.button("Bloquer IP"):
                if ip_to_block:
                    cyber_monitor.block_ip(ip_to_block)
                    st.success(f"IP {ip_to_block} bloquée")
        
        with col2:
            if st.button("🔄 Refresh rapport"):
                st.rerun()
    
    # ============================================
    # Tab Conformité
    # ============================================
    with tab3:
        st.subheader("📋 Conformité RC/ANDI/AAPI")
        
        from security import get_compliance_manager
        compliance = get_compliance_manager()
        
        report = compliance.generate_compliance_report()
        
        # Status
        st.success(f"✅ **{report.get('compliance_status', 'N/A')}**")
        
        # Infos système
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown(f"""
            ### Système
            
            **Nom:** {report.get('system')}
            
            **Niveau autonomie:** {report.get('autonomy_level')}
            
            **Rôle validation humaine:** {report.get('human_validation_role')}
            """)
        
        with col2:
            st.markdown(f"""
            ### Statistiques
            
            **Décisions totales:** {report.get('total_decisions', 0)}
            
            **Décisions autonomes:** {report.get('autonomous_decisions', 0)}
            
            **Validées CEO:** {report.get('ceo_validated_decisions', 0)}
            """)
        
        st.markdown("---")
        
        # Hash audit trail
        st.subheader("🔐 Intégrité Audit Trail")
        
        st.code(f"Hash: {report.get('audit_trail_hash', 'N/A')}")
        
        st.info("""
        Ce hash cryptographique garantit l'intégrité de l'historique des décisions.
        Toute modification serait détectée automatiquement.
        """)
        
        # Export rapport
        if st.button("📥 Exporter Rapport Conformité"):
            import json
            st.download_button(
                label="Télécharger JSON",
                data=json.dumps(report, indent=2, ensure_ascii=False),
                file_name=f"conformite_{datetime.now().strftime('%Y%m%d')}.json",
                mime="application/json"
            )
