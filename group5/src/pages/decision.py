"""
Dashboard Streamlit - Page Décision IA
"""
import streamlit as st
import json
from datetime import datetime

def render_decision(decision_engine):
    """Rendu de la page Décision IA"""
    
    st.header("🧠 Décision Automatique IA")
    
    st.info("""
    **CERVEAU DIGITAL ALLO MAISON 5.0** - Système autonome à 99%
    
    Décision automatique matière et process sans intervention humaine.
    Seules les décisions stratégiques requièrent validation CEO.
    """)
    
    st.markdown("---")
    
    # Formulaire de spécifications produit
    st.subheader("📋 Spécifications Produit")
    
    col1, col2 = st.columns(2)
    
    with col1:
        application = st.text_input(
            "Application",
            placeholder="Ex: joint automobile, revêtement sol, isolation thermique..."
        )
        
        geometry = st.selectbox(
            "Géométrie",
            ["pièce 3D", "profile", "tube", "film", "shell", "tray", "blister", "autre"]
        )
        
        quantity = st.number_input(
            "Quantité (pcs)",
            min_value=1,
            value=1000,
            step=100
        )
    
    with col2:
        volume = st.number_input(
            "Volume pièce (cm³)",
            min_value=1,
            value=100
        )
        
        thickness = st.number_input(
            "Épaisseur (mm)",
            min_value=0.1,
            value=3.0,
            step=0.5
        )
        
        export_market = st.selectbox(
            "Marché export",
            ["Local", "MENA", "Afrique", "Europe"]
        )
    
    st.markdown("---")
    
    # Contraintes
    st.subheader("⚙️ Contraintes")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        max_cost = st.number_input(
            "Coût max (€/unité)",
            min_value=0.0,
            value=0.0,
            help="0 = pas de contrainte"
        )
    
    with col2:
        max_delay = st.number_input(
            "Délai max (jours)",
            min_value=0,
            value=0,
            help="0 = pas de contrainte"
        )
    
    with col3:
        recycled_required = st.checkbox(
            "Matière recyclée requise",
            value=False
        )
    
    st.markdown("---")
    
    # Bouton de décision
    if st.button("🚀 Lancer Décision Automatique", type="primary", use_container_width=True):
        
        if not application:
            st.warning("Veuillez spécifier une application")
        else:
            with st.spinner("🧠 Analyse en cours..."):
                # Préparer les specs
                specs = {
                    "application": application,
                    "geometry": geometry,
                    "quantity": quantity,
                    "dimensions": {
                        "volume_cm3": volume,
                        "thickness_mm": thickness
                    }
                }
                
                constraints = {
                    "max_cost": max_cost if max_cost > 0 else None,
                    "max_delay_days": max_delay if max_delay > 0 else None,
                    "recycled_required": recycled_required,
                    "export_market": export_market if export_market != "Local" else None
                }
                
                # Appeler le moteur de décision (sync pour Streamlit)
                import asyncio
                decision = asyncio.run(
                    decision_engine.decide_material_process(specs, constraints)
                )
                
                # Afficher résultat
                st.success("✅ Décision générée automatiquement")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.subheader("🧪 Matière Sélectionnée")
                    
                    st.markdown(f"""
                    ### {decision.get('material_name', decision.get('material_code'))}
                    
                    **Code:** `{decision.get('material_code')}`
                    
                    **Justification:** {decision.get('material_justification', 'N/A')}
                    
                    **Alternative:** {decision.get('alternative_material', 'N/A')}
                    
                    **Facteur coût:** x{decision.get('estimated_cost_factor', 1.0)}
                    """)
                
                with col2:
                    st.subheader("⚙️ Process Sélectionné")
                    
                    process_code = decision.get('process_code', 'INJ')
                    process_names = {
                        "INJ": "Injection",
                        "EXT": "Extrusion",
                        "THF": "Thermoformage",
                        "PNT": "Peinture robotisée",
                        "RCY": "Recyclage"
                    }
                    
                    st.markdown(f"""
                    ### {process_names.get(process_code, process_code)}
                    
                    **Code:** `{process_code}`
                    
                    **Paramètres:**
                    ```json
                    {json.dumps(decision.get('process_params', {}), indent=2)}
                    ```
                    
                    **Temps cycle estimé:** {decision.get('estimated_cycle_time', 'N/A')} s
                    """)
                
                # Méta-informations
                st.markdown("---")
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    source = decision.get('decision_source', 'RULES')
                    source_icon = "🤖" if source == "AI_LLM" else "📋"
                    st.info(f"{source_icon} Source: **{source}**")
                
                with col2:
                    confidence = decision.get('confidence', 0.85) * 100
                    st.info(f"📊 Confiance: **{confidence:.0f}%**")
                
                with col3:
                    autonomous = not decision.get('requires_ceo_validation', False)
                    if autonomous:
                        st.success("✅ Décision **AUTONOME**")
                    else:
                        st.warning("⚠️ Validation **CEO requise**")
                
                # Risques qualité
                risks = decision.get('quality_risks', [])
                if risks:
                    st.warning("⚠️ Risques qualité identifiés:")
                    for risk in risks:
                        st.markdown(f"- {risk}")
                
                # JSON complet
                with st.expander("📄 Voir décision complète (JSON)"):
                    st.json(decision)
    
    st.markdown("---")
    
    # Matériaux disponibles
    st.subheader("📚 Référentiel Matériaux")
    
    materials = decision_engine.material_knowledge
    
    cols = st.columns(4)
    for i, (code, info) in enumerate(materials.items()):
        with cols[i % 4]:
            with st.expander(f"**{code}** - {info['name']}"):
                st.markdown(f"""
                **Applications:** {', '.join(info.get('applications', [])[:3])}
                
                **Process compatibles:** {', '.join(info.get('compatible_processes', []))}
                
                **Facteur coût:** x{info.get('cost_factor', 1.0)}
                """)
