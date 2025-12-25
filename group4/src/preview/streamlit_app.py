"""
Interface de prévisualisation Streamlit
Pour preview des Business Plans et Catalogues
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import json
import sys

# Ajouter le chemin parent pour les imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.config import settings
from src.models import (
    BusinessPlanRequest, 
    CatalogRequest, 
    ProductEntry,
    CatalogFormat,
    CatalogStyle,
    ForecastMethod
)
from src.business import BusinessPlanGenerator
from src.catalog import CatalogGenerator
from src.forecasting import AIForecaster


def main():
    """Application Streamlit principale"""
    
    st.set_page_config(
        page_title="RIBIF - Business & Catalogue",
        page_icon="📊",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Style personnalisé
    st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        color: #1a237e;
        font-weight: bold;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
    }
    .metric-card {
        background: linear-gradient(135deg, #1a237e, #283593);
        color: white;
        padding: 1.5rem;
        border-radius: 10px;
        text-align: center;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 24px;
    }
    .stTabs [data-baseweb="tab"] {
        padding: 10px 20px;
        font-weight: 600;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.image("https://via.placeholder.com/200x60?text=RIBIF", width=200)
        st.markdown("---")
        
        module = st.radio(
            "📦 Sélectionner un module",
            ["🏢 Business Plan", "📚 Catalogue Produits", "📁 Fichiers Générés"]
        )
        
        st.markdown("---")
        st.markdown("### ⚙️ Configuration")
        st.info(f"PDF Engine: {settings.pdf_engine}")
        st.info(f"AI Forecasting: {'✅' if settings.ai_forecasting_enabled else '❌'}")
    
    # Contenu principal
    st.markdown('<p class="main-header">📊 RIBIF - Business & Catalogue</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Module 7 & 9 - Génération Documents</p>', unsafe_allow_html=True)
    st.markdown("---")
    
    if "Business Plan" in module:
        render_business_plan_module()
    elif "Catalogue" in module:
        render_catalog_module()
    else:
        render_files_module()


def render_business_plan_module():
    """Module Business Plan"""
    
    st.header("🏢 Générateur de Business Plan")
    
    tab1, tab2, tab3 = st.tabs(["📝 Nouveau Plan", "📈 Prévisions AI", "📊 Analyse"])
    
    with tab1:
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Informations Projet")
            project_name = st.text_input("Nom du projet", "Projet Industriel RIBIF")
            company_name = st.text_input("Nom de l'entreprise", "RIBIF Industries")
            
            st.subheader("Investissements")
            equipment = st.number_input("Équipements (€)", value=500000, step=10000)
            installation = st.number_input("Installation (€)", value=50000, step=5000)
            training = st.number_input("Formation (€)", value=20000, step=1000)
            software = st.number_input("Logiciels (€)", value=30000, step=1000)
        
        with col2:
            st.subheader("Paramètres Financiers")
            discount_rate = st.slider("Taux d'actualisation (%)", 5, 15, 8) / 100
            tax_rate = st.slider("Taux d'imposition (%)", 15, 35, 25) / 100
            depreciation_years = st.slider("Durée d'amortissement (ans)", 3, 10, 5)
            
            st.subheader("Projections de Revenus")
            revenues = []
            cols = st.columns(5)
            for i, col in enumerate(cols):
                with col:
                    rev = st.number_input(f"An {i+1}", value=200000 + i * 150000, step=10000, key=f"rev_{i}")
                    revenues.append(rev)
        
        st.subheader("Coûts Opérationnels Annuels")
        col1, col2, col3 = st.columns(3)
        with col1:
            salaries = st.number_input("Salaires (€)", value=150000, step=5000)
            maintenance = st.number_input("Maintenance (€)", value=25000, step=1000)
        with col2:
            energy = st.number_input("Énergie (€)", value=15000, step=1000)
            materials = st.number_input("Matières (€)", value=50000, step=1000)
        with col3:
            other_costs = st.number_input("Autres (€)", value=10000, step=1000)
        
        if st.button("🚀 Générer Business Plan", type="primary", use_container_width=True):
            with st.spinner("Génération en cours..."):
                request = BusinessPlanRequest(
                    project_name=project_name,
                    company_name=company_name,
                    investments={
                        "equipment": equipment,
                        "installation": installation,
                        "training": training,
                        "software": software
                    },
                    revenue_projections=revenues,
                    operating_costs={
                        "salaries": salaries,
                        "maintenance": maintenance,
                        "energy": energy,
                        "materials": materials,
                        "other": other_costs
                    }
                )
                request.financial_params.discount_rate = discount_rate
                request.financial_params.tax_rate = tax_rate
                
                generator = BusinessPlanGenerator()
                filepath, result = generator.generate(request)
                
                st.success(f"✅ Business Plan généré: {filepath.name}")
                
                # Afficher les résultats
                col1, col2, col3, col4 = st.columns(4)
                col1.metric("VAN", f"{result.npv:,.0f} €")
                col2.metric("TRI", f"{result.irr:.1%}")
                col3.metric("Payback", f"{result.payback_period:.1f} ans")
                col4.metric("Indice Profitabilité", f"{result.profitability_index:.2f}")
                
                st.info(result.recommendation)
                
                # Téléchargement
                with open(filepath, "rb") as f:
                    st.download_button(
                        "📥 Télécharger Excel",
                        f.read(),
                        file_name=filepath.name,
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    )
    
    with tab2:
        st.subheader("📈 Prévisions AI")
        
        col1, col2 = st.columns(2)
        with col1:
            base_revenue = st.number_input("Revenu de base (€)", value=100000, step=10000)
            years = st.slider("Années de projection", 3, 10, 5)
            sector = st.selectbox("Secteur", ["manufacturing", "technology", "retail", "services"])
        with col2:
            market = st.selectbox("Conditions marché", ["stable", "growing", "declining"])
            method = st.selectbox("Méthode", ["Monte Carlo", "Linéaire", "Exponentielle"])
        
        if st.button("🔮 Générer Prévisions", use_container_width=True):
            from models import AIForecastRequest
            forecaster = AIForecaster()
            
            method_map = {
                "Monte Carlo": ForecastMethod.MONTE_CARLO,
                "Linéaire": ForecastMethod.LINEAR,
                "Exponentielle": ForecastMethod.EXPONENTIAL
            }
            
            request = AIForecastRequest(
                projection_years=years,
                industry_sector=sector,
                market_conditions=market
            )
            
            result = forecaster.forecast_revenue(request, base_revenue, method_map[method])
            
            # Graphique
            df = pd.DataFrame({
                "Année": [f"An {i+1}" for i in range(years)],
                "Projection": result.values,
                "Confiance -": result.confidence_lower,
                "Confiance +": result.confidence_upper
            })
            
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=df["Année"], y=df["Confiance +"],
                fill=None, mode='lines', line_color='rgba(26, 35, 126, 0.2)',
                name="Limite haute"
            ))
            fig.add_trace(go.Scatter(
                x=df["Année"], y=df["Confiance -"],
                fill='tonexty', mode='lines', line_color='rgba(26, 35, 126, 0.2)',
                name="Limite basse"
            ))
            fig.add_trace(go.Scatter(
                x=df["Année"], y=df["Projection"],
                mode='lines+markers', line_color='#1a237e', line_width=3,
                name="Projection"
            ))
            fig.update_layout(title="Prévisions de Revenus", yaxis_title="€")
            st.plotly_chart(fig, use_container_width=True)
            
            # Insights
            st.subheader("💡 Insights")
            for insight in result.insights:
                st.write(f"• {insight}")
            
            st.metric("Score de confiance", f"{result.confidence_score:.0%}")
    
    with tab3:
        st.subheader("📊 Analyse Interactive")
        st.info("Chargez un fichier ou générez un plan pour voir l'analyse")


def render_catalog_module():
    """Module Catalogue"""
    
    st.header("📚 Générateur de Catalogue")
    
    tab1, tab2 = st.tabs(["📝 Créer Catalogue", "👁️ Prévisualisation"])
    
    with tab1:
        col1, col2 = st.columns([2, 1])
        
        with col1:
            catalog_name = st.text_input("Nom du catalogue", "Catalogue Produits 2025")
            
            st.subheader("Produits")
            
            # Éditeur de produits
            if "products" not in st.session_state:
                st.session_state.products = []
            
            with st.expander("➕ Ajouter un produit", expanded=len(st.session_state.products) == 0):
                sku = st.text_input("SKU", "PROD-001")
                name = st.text_input("Nom produit", "Produit Example")
                category = st.text_input("Catégorie", "Équipements")
                description = st.text_area("Description", "Description du produit...")
                
                c1, c2, c3 = st.columns(3)
                with c1:
                    price = st.number_input("Prix (€)", value=99.99, step=0.01)
                with c2:
                    unit = st.text_input("Unité", "pièce")
                with c3:
                    lead_time = st.number_input("Délai (jours)", value=7, min_value=1)
                
                if st.button("Ajouter produit"):
                    st.session_state.products.append({
                        "sku": sku,
                        "name": name,
                        "category": category,
                        "description": description,
                        "price": price,
                        "unit": unit,
                        "lead_time_days": lead_time,
                        "min_order_qty": 1,
                        "specifications": {},
                        "in_stock": True
                    })
                    st.success(f"Produit {name} ajouté!")
                    st.rerun()
            
            # Liste des produits
            if st.session_state.products:
                st.write(f"**{len(st.session_state.products)} produit(s) ajouté(s)**")
                for i, p in enumerate(st.session_state.products):
                    col_a, col_b = st.columns([4, 1])
                    with col_a:
                        st.write(f"• **{p['name']}** ({p['sku']}) - {p['price']}€")
                    with col_b:
                        if st.button("🗑️", key=f"del_{i}"):
                            st.session_state.products.pop(i)
                            st.rerun()
        
        with col2:
            st.subheader("Options")
            
            format_options = {
                "HTML": CatalogFormat.HTML,
                "PDF": CatalogFormat.PDF,
                "Excel": CatalogFormat.EXCEL,
                "JSON": CatalogFormat.JSON,
                "Web Interactif": CatalogFormat.WEB
            }
            selected_format = st.selectbox("Format de sortie", list(format_options.keys()))
            
            include_prices = st.checkbox("Inclure les prix", value=True)
            include_specs = st.checkbox("Inclure les spécifications", value=True)
            group_by_cat = st.checkbox("Grouper par catégorie", value=True)
            
            st.subheader("Style")
            primary_color = st.color_picker("Couleur primaire", "#1a237e")
            accent_color = st.color_picker("Couleur accent", "#2e7d32")
        
        if st.button("🚀 Générer Catalogue", type="primary", use_container_width=True):
            if not st.session_state.products:
                st.error("Ajoutez au moins un produit!")
            else:
                with st.spinner("Génération en cours..."):
                    products = [ProductEntry(**p) for p in st.session_state.products]
                    
                    style = CatalogStyle(
                        primary_color=primary_color,
                        accent_color=accent_color
                    )
                    
                    request = CatalogRequest(
                        catalog_name=catalog_name,
                        products=products,
                        format=format_options[selected_format],
                        include_prices=include_prices,
                        include_specs=include_specs,
                        group_by_category=group_by_cat,
                        style=style.model_dump()  # Convertir en dict pour Pydantic v2
                    )
                    
                    generator = CatalogGenerator()
                    filepath = generator.generate(request)
                    
                    st.success(f"✅ Catalogue généré: {filepath.name}")
                    
                    # Téléchargement
                    with open(filepath, "rb") as f:
                        mime_types = {
                            ".html": "text/html",
                            ".pdf": "application/pdf",
                            ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            ".json": "application/json"
                        }
                        st.download_button(
                            "📥 Télécharger",
                            f.read(),
                            file_name=filepath.name,
                            mime=mime_types.get(filepath.suffix, "application/octet-stream")
                        )
    
    with tab2:
        st.subheader("👁️ Prévisualisation")
        if st.session_state.get("products"):
            # Afficher une prévisualisation simple
            for p in st.session_state.products[:5]:
                with st.container():
                    st.markdown(f"""
                    <div style="border:1px solid #ddd; padding:1rem; margin:0.5rem 0; border-radius:8px;">
                        <h4 style="color:#1a237e;">{p['name']}</h4>
                        <p>SKU: {p['sku']} | Catégorie: {p['category']}</p>
                        <p style="color:#2e7d32; font-size:1.2rem; font-weight:bold;">{p['price']} € / {p['unit']}</p>
                    </div>
                    """, unsafe_allow_html=True)
        else:
            st.info("Ajoutez des produits pour voir la prévisualisation")


def render_files_module():
    """Module gestion des fichiers"""
    
    st.header("📁 Fichiers Générés")
    
    # Liste des fichiers
    files = list(settings.output_dir.glob("*"))
    
    if not files:
        st.info("Aucun fichier généré. Créez un Business Plan ou Catalogue pour commencer.")
        return
    
    # Stats
    col1, col2, col3 = st.columns(3)
    col1.metric("Total fichiers", len(files))
    col2.metric("Business Plans", len([f for f in files if "BusinessPlan" in f.name]))
    col3.metric("Catalogues", len([f for f in files if "Catalogue" in f.name]))
    
    st.markdown("---")
    
    # Tableau des fichiers
    file_data = []
    for f in sorted(files, key=lambda x: x.stat().st_mtime, reverse=True):
        file_data.append({
            "Nom": f.name,
            "Format": f.suffix[1:].upper() if f.suffix else "?",
            "Taille": f"{f.stat().st_size / 1024:.1f} KB",
            "Modifié": pd.Timestamp.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
        })
    
    df = pd.DataFrame(file_data)
    st.dataframe(df, use_container_width=True)
    
    # Actions
    st.subheader("Actions")
    
    # Filtrer uniquement les fichiers (pas les dossiers)
    file_names = [f.name for f in files if f.is_file()]
    
    if not file_names:
        st.info("Aucun fichier disponible")
        return
    
    selected_file = st.selectbox("Sélectionner un fichier", file_names)
    
    col1, col2 = st.columns(2)
    
    with col1:
        filepath = settings.output_dir / selected_file
        with open(filepath, "rb") as f:
            st.download_button(
                "📥 Télécharger",
                f.read(),
                file_name=selected_file,
                use_container_width=True
            )
    
    with col2:
        if st.button("🗑️ Supprimer", use_container_width=True):
            filepath.unlink()
            st.success(f"Fichier {selected_file} supprimé")
            st.rerun()


if __name__ == "__main__":
    main()
