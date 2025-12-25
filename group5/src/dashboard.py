"""
CERVEAU DIGITAL ALLO MAISON 5.0
Dashboard Principal Streamlit

Système autonome (99%) de pilotage usine Industry 5.0
- Décision automatique matière/process
- Pilotage production & logistique
- Jumeau numérique temps réel
- Optimisation TCO/délais/énergie
- Sécurité industrielle & cybersécurité
"""
import streamlit as st
import asyncio
from datetime import datetime

# Configuration page
st.set_page_config(
    page_title="CERVEAU DIGITAL ALLO MAISON 5.0",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Imports locaux
from config import SYSTEM_NAME, DEBUG, FACTORY_ZONES, MATERIALS, PROCESSES

# Imports des modules
from twin import get_twin_engine, get_maintenance_engine
from core import get_decision_engine, get_orchestrator
from optimization import get_tco_calculator, get_scheduler, get_energy_optimizer
from security import get_atex_monitor, get_cyber_monitor, get_compliance_manager

# Imports des pages
from pages import (
    render_overview,
    render_machines,
    render_maintenance,
    render_decision,
    render_security,
    render_optimization,
    render_twin
)


def init_session_state():
    """Initialise l'état de session Streamlit"""
    if "initialized" not in st.session_state:
        st.session_state.initialized = True
        st.session_state.twin = get_twin_engine()
        st.session_state.maintenance = get_maintenance_engine()
        st.session_state.decision = get_decision_engine()
        st.session_state.orchestrator = get_orchestrator()
        st.session_state.tco = get_tco_calculator()
        st.session_state.scheduler = get_scheduler()
        st.session_state.energy = get_energy_optimizer()
        st.session_state.atex = get_atex_monitor()
        st.session_state.cyber = get_cyber_monitor()
        st.session_state.compliance = get_compliance_manager()
        st.session_state.last_refresh = datetime.now()


def sidebar():
    """Barre latérale de navigation"""
    with st.sidebar:
        st.image("https://via.placeholder.com/200x80?text=ALLO+MAISON", use_container_width=True)
        
        st.title("🧠 CERVEAU DIGITAL")
        st.caption("Version 5.0 - Industry 5.0")
        
        st.markdown("---")
        
        # Navigation
        page = st.radio(
            "Navigation",
            [
                "🧪 Twin",
                "🎛️ Vue d'ensemble",
                "🏭 Machines",
                "🔧 Maintenance IA",
                "🧠 Décision IA",
                "📊 Optimisation",
                "🔒 Sécurité"
            ],
            label_visibility="collapsed"
        )
        
        st.markdown("---")
        
        # Infos système
        st.subheader("📡 Système")
        
        twin = st.session_state.twin
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Machines", len(twin.machines))
        with col2:
            st.metric("Zones", len(twin.zones))
        
        # Bouton refresh
        if st.button("🔄 Actualiser", use_container_width=True):
            twin.update_simulation()
            st.session_state.last_refresh = datetime.now()
            st.rerun()
        
        st.caption(f"Dernière MAJ: {st.session_state.last_refresh.strftime('%H:%M:%S')}")
        
        st.markdown("---")
        
        # Mode debug
        if DEBUG:
            with st.expander("🐛 Debug"):
                st.json({
                    "machines": len(twin.machines),
                    "zones": len(twin.zones),
                    "sensors": len(twin.sensors),
                    "alerts": len(twin.alerts)
                })
        
        # Footer
        st.markdown("---")
        st.caption("© 2024 ALLO MAISON")
        st.caption("Autonomie: 99% | CEO: Validation stratégique")
        
        return page


def main():
    """Point d'entrée principal"""
    
    # Initialisation
    init_session_state()
    
    # Récupérer composants
    twin = st.session_state.twin
    maintenance = st.session_state.maintenance
    decision = st.session_state.decision
    tco = st.session_state.tco
    scheduler = st.session_state.scheduler
    energy = st.session_state.energy
    atex = st.session_state.atex
    cyber = st.session_state.cyber
    
    # Sidebar et navigation
    page = sidebar()
    
    # Header
    st.markdown(f"""
    <div style="text-align: center; padding: 10px; background: linear-gradient(90deg, #1e3a5f, #2d5a87); 
                border-radius: 10px; margin-bottom: 20px;">
        <h1 style="color: white; margin: 0;">🧠 {SYSTEM_NAME}</h1>
        <p style="color: #87CEEB; margin: 5px 0 0 0;">
            Système autonome Industry 5.0 | Validation CEO stratégique uniquement
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Calculer KPIs
    kpis = twin.calculate_kpis()
    
    # Router pages
    if page == "🧪 Twin":
        render_twin(twin)

    elif page == "🎛️ Vue d'ensemble":
        render_overview(twin, kpis)
    
    elif page == "🏭 Machines":
        render_machines(twin)
    
    elif page == "🔧 Maintenance IA":
        render_maintenance(twin, maintenance)
    
    elif page == "🧠 Décision IA":
        render_decision(decision)
    
    elif page == "📊 Optimisation":
        render_optimization(twin, tco, scheduler, energy)
    
    elif page == "🔒 Sécurité":
        render_security(twin, atex, cyber)
    
    # Footer global
    st.markdown("---")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.caption(f"🕐 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    with col2:
        st.caption(f"🏭 {len(twin.machines)} machines | {len(twin.zones)} zones")
    with col3:
        st.caption("🤖 Autonomie 99% | 🔐 ATEX | 🛡️ Cyber OK")


if __name__ == "__main__":
    main()
