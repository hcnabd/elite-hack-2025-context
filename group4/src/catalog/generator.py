"""
Module Catalogue - Générateur multi-format
"""
from pathlib import Path
from datetime import datetime
from typing import List, Optional
import json

import pandas as pd
from jinja2 import Environment, FileSystemLoader, BaseLoader
from loguru import logger

from src.models import CatalogRequest, CatalogFormat, ProductEntry, CatalogStyle
from src.config import settings
from src.pdf import PDFFactory, ReportLabGenerator


class CatalogTemplateEngine:
    """Moteur de templates pour les catalogues"""
    
    # Template HTML par défaut
    DEFAULT_HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ catalog_name }} - Catalogue Produits</title>
    <style>
        :root {
            --primary: {{ style.primary_color }};
            --secondary: {{ style.secondary_color }};
            --accent: {{ style.accent_color }};
        }
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: {{ style.font_family }}; background: #f5f5f5; color: #333; }
        
        .header {
            background: linear-gradient(135deg, var(--primary), var(--secondary));
            color: white;
            padding: 3rem 2rem;
            text-align: center;
        }
        .header h1 { font-size: 2.5rem; margin-bottom: 0.5rem; }
        .header p { opacity: 0.9; }
        {% if style.logo_url %}
        .logo { max-height: 60px; margin-bottom: 1rem; }
        {% endif %}
        
        .container { max-width: 1400px; margin: 0 auto; padding: 2rem; }
        
        .stats-bar {
            display: flex;
            justify-content: center;
            gap: 3rem;
            padding: 1.5rem;
            background: white;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.05);
            margin-bottom: 2rem;
        }
        .stat { text-align: center; }
        .stat-value { font-size: 2rem; font-weight: bold; color: var(--primary); }
        .stat-label { font-size: 0.85rem; color: #666; }
        
        .category-section { margin-bottom: 3rem; }
        .category-title {
            font-size: 1.5rem;
            color: var(--primary);
            border-bottom: 3px solid var(--accent);
            padding-bottom: 0.5rem;
            margin-bottom: 1.5rem;
        }
        
        .products-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
            gap: 1.5rem;
        }
        
        .product-card {
            background: white;
            border-radius: 12px;
            box-shadow: 0 2px 15px rgba(0,0,0,0.08);
            overflow: hidden;
            transition: all 0.3s ease;
        }
        .product-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 8px 25px rgba(0,0,0,0.12);
        }
        
        .product-image {
            height: 200px;
            background: linear-gradient(135deg, #e8e8e8, #f5f5f5);
            display: flex;
            align-items: center;
            justify-content: center;
            position: relative;
        }
        .product-image img {
            max-height: 100%;
            max-width: 100%;
            object-fit: cover;
        }
        .product-image .placeholder { font-size: 4rem; opacity: 0.3; }
        
        .product-badges {
            position: absolute;
            top: 10px;
            left: 10px;
            display: flex;
            gap: 5px;
        }
        .badge {
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 0.7rem;
            font-weight: bold;
            text-transform: uppercase;
        }
        .badge-stock { background: var(--accent); color: white; }
        .badge-new { background: #ff5722; color: white; }
        
        .product-info { padding: 1.5rem; }
        .product-category {
            color: #888;
            font-size: 0.75rem;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 0.5rem;
        }
        .product-name {
            font-size: 1.2rem;
            font-weight: 600;
            color: var(--primary);
            margin-bottom: 0.3rem;
        }
        .product-sku { color: #999; font-size: 0.85rem; }
        .product-description {
            color: #666;
            font-size: 0.9rem;
            margin: 1rem 0;
            line-height: 1.5;
        }
        
        .product-price {
            font-size: 1.6rem;
            font-weight: bold;
            color: var(--accent);
            margin: 1rem 0;
        }
        .product-price .unit { font-size: 0.9rem; color: #666; font-weight: normal; }
        
        .product-specs {
            border-top: 1px solid #eee;
            padding-top: 1rem;
            margin-top: 1rem;
        }
        .spec-row {
            display: flex;
            justify-content: space-between;
            padding: 0.4rem 0;
            font-size: 0.85rem;
            border-bottom: 1px dashed #eee;
        }
        .spec-row:last-child { border-bottom: none; }
        .spec-label { color: #888; }
        .spec-value { font-weight: 500; }
        
        .certifications {
            display: flex;
            gap: 5px;
            flex-wrap: wrap;
            margin-top: 1rem;
        }
        .cert-badge {
            background: #e3f2fd;
            color: #1565c0;
            padding: 3px 8px;
            border-radius: 4px;
            font-size: 0.7rem;
        }
        
        .footer {
            background: var(--primary);
            color: white;
            text-align: center;
            padding: 2rem;
            margin-top: 3rem;
        }
        
        @media print {
            .product-card { break-inside: avoid; page-break-inside: avoid; }
            .header { padding: 1.5rem; }
            body { background: white; }
        }
        
        @media (max-width: 768px) {
            .products-grid { grid-template-columns: 1fr; }
            .stats-bar { flex-direction: column; gap: 1rem; }
        }
    </style>
</head>
<body>
    <div class="header">
        {% if style.logo_url %}
        <img src="{{ style.logo_url }}" alt="Logo" class="logo">
        {% endif %}
        <h1>{{ catalog_name }}</h1>
        <p>Catalogue Produits - {{ date }}</p>
    </div>
    
    <div class="container">
        <div class="stats-bar">
            <div class="stat">
                <div class="stat-value">{{ products|length }}</div>
                <div class="stat-label">Produits</div>
            </div>
            <div class="stat">
                <div class="stat-value">{{ categories|length }}</div>
                <div class="stat-label">Catégories</div>
            </div>
            {% if include_prices %}
            <div class="stat">
                <div class="stat-value">{{ "%.0f"|format(avg_price) }} €</div>
                <div class="stat-label">Prix moyen</div>
            </div>
            {% endif %}
        </div>
        
        {% if group_by_category %}
        {% for category, cat_products in grouped_products.items() %}
        <div class="category-section">
            <h2 class="category-title">{{ category }} ({{ cat_products|length }})</h2>
            <div class="products-grid">
                {% for product in cat_products %}
                {{ render_product_card(product) }}
                {% endfor %}
            </div>
        </div>
        {% endfor %}
        {% else %}
        <div class="products-grid">
            {% for product in products %}
            {{ render_product_card(product) }}
            {% endfor %}
        </div>
        {% endif %}
    </div>
    
    <div class="footer">
        <p>© {{ year }} - Généré par RIBIF</p>
        <p>{{ products|length }} produits au catalogue</p>
    </div>
</body>
</html>

{% macro render_product_card(product) %}
<div class="product-card">
    <div class="product-image">
        {% if product.image_url %}
        <img src="{{ product.image_url }}" alt="{{ product.name }}">
        {% else %}
        <span class="placeholder">📦</span>
        {% endif %}
        <div class="product-badges">
            {% if product.in_stock %}
            <span class="badge badge-stock">En stock</span>
            {% endif %}
        </div>
    </div>
    <div class="product-info">
        <div class="product-category">{{ product.category }}</div>
        <h3 class="product-name">{{ product.name }}</h3>
        <p class="product-sku">Réf: {{ product.sku }}</p>
        
        {% if product.description %}
        <p class="product-description">{{ product.description[:150] }}{% if product.description|length > 150 %}...{% endif %}</p>
        {% endif %}
        
        {% if include_prices %}
        <div class="product-price">
            {{ "%.2f"|format(product.price) }} €
            <span class="unit">/ {{ product.unit }}</span>
        </div>
        {% endif %}
        
        {% if include_specs %}
        <div class="product-specs">
            <div class="spec-row">
                <span class="spec-label">Délai</span>
                <span class="spec-value">{{ product.lead_time_days }} jours</span>
            </div>
            <div class="spec-row">
                <span class="spec-label">Qté min</span>
                <span class="spec-value">{{ product.min_order_qty }} {{ product.unit }}(s)</span>
            </div>
            {% for key, value in product.specifications.items() %}
            <div class="spec-row">
                <span class="spec-label">{{ key }}</span>
                <span class="spec-value">{{ value }}</span>
            </div>
            {% endfor %}
        </div>
        {% endif %}
        
        {% if product.certifications %}
        <div class="certifications">
            {% for cert in product.certifications %}
            <span class="cert-badge">{{ cert }}</span>
            {% endfor %}
        </div>
        {% endif %}
    </div>
</div>
{% endmacro %}
    """
    
    def __init__(self):
        self.jinja_env = Environment(
            loader=BaseLoader(),
            autoescape=True
        )
    
    def render_html(self, request: CatalogRequest) -> str:
        """Rend le template HTML"""
        template = self.jinja_env.from_string(self.DEFAULT_HTML_TEMPLATE)
        
        products_data = [p.model_dump() for p in request.products]
        
        # Grouper par catégorie
        grouped = {}
        for p in products_data:
            cat = p['category']
            if cat not in grouped:
                grouped[cat] = []
            grouped[cat].append(p)
        
        # Trier selon le critère demandé
        for cat in grouped:
            if request.sort_by == 'name':
                grouped[cat].sort(key=lambda x: x['name'])
            elif request.sort_by == 'price':
                grouped[cat].sort(key=lambda x: x['price'])
            elif request.sort_by == 'sku':
                grouped[cat].sort(key=lambda x: x['sku'])
        
        # Calculer stats
        avg_price = sum(p['price'] for p in products_data) / len(products_data) if products_data else 0
        
        return template.render(
            catalog_name=request.catalog_name,
            products=products_data,
            grouped_products=grouped,
            categories=list(grouped.keys()),
            style=request.style.model_dump(),
            include_prices=request.include_prices,
            include_specs=request.include_specs,
            group_by_category=request.group_by_category,
            avg_price=avg_price,
            date=datetime.now().strftime("%d/%m/%Y"),
            year=datetime.now().year
        )


class CatalogGenerator:
    """Générateur de catalogues multi-format"""
    
    def __init__(self):
        self.template_engine = CatalogTemplateEngine()
        self.pdf_factory = PDFFactory()
    
    def generate(self, request: CatalogRequest) -> Path:
        """Génère le catalogue dans le format demandé"""
        logger.info(f"Génération catalogue: {request.catalog_name} ({request.format})")
        
        generators = {
            CatalogFormat.HTML: self._generate_html,
            CatalogFormat.PDF: self._generate_pdf,
            CatalogFormat.EXCEL: self._generate_excel,
            CatalogFormat.JSON: self._generate_json,
            CatalogFormat.WEB: self._generate_web_export
        }
        
        generator = generators.get(request.format)
        if not generator:
            raise ValueError(f"Format non supporté: {request.format}")
        
        return generator(request)
    
    def _generate_html(self, request: CatalogRequest) -> Path:
        """Génère un catalogue HTML"""
        html_content = self.template_engine.render_html(request)
        
        filename = f"Catalogue_{request.catalog_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        filepath = settings.output_dir / filename
        filepath.write_text(html_content, encoding='utf-8')
        
        logger.info(f"Catalogue HTML généré: {filepath}")
        return filepath
    
    def _generate_pdf(self, request: CatalogRequest) -> Path:
        """Génère un catalogue PDF"""
        filename = f"Catalogue_{request.catalog_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        filepath = settings.output_dir / filename
        
        # Si CraftMyPDF est demandé et disponible
        if request.use_craftmypdf:
            try:
                from src.pdf import CraftMyPDFGenerator
                craft_gen = CraftMyPDFGenerator()
                if craft_gen.is_available() and request.craftmypdf_template_id:
                    products_data = [p.model_dump() for p in request.products]
                    return craft_gen.generate_with_merge(
                        products_data,
                        request.craftmypdf_template_id,
                        filepath
                    )
            except Exception as e:
                logger.warning(f"CraftMyPDF échoué, fallback local: {e}")
        
        # Fallback: ReportLab
        try:
            reportlab_gen = ReportLabGenerator()
            if reportlab_gen.is_available():
                products_data = [p.model_dump() for p in request.products]
                return reportlab_gen.generate_catalog_pdf(
                    products_data,
                    request.catalog_name,
                    filepath,
                    request.include_prices,
                    request.style.model_dump()
                )
        except Exception as e:
            logger.warning(f"ReportLab échoué: {e}")
        
        # Dernier fallback: WeasyPrint depuis HTML
        try:
            from src.pdf import WeasyPrintGenerator
            weasy_gen = WeasyPrintGenerator()
            if weasy_gen.is_available():
                html_content = self.template_engine.render_html(request)
                return weasy_gen.generate_from_html(html_content, filepath)
        except Exception as e:
            logger.error(f"Tous les générateurs PDF ont échoué: {e}")
            # Sauvegarder en HTML comme fallback final
            filepath = filepath.with_suffix('.html')
            html_content = self.template_engine.render_html(request)
            filepath.write_text(html_content, encoding='utf-8')
            return filepath
        
        return filepath
    
    def _generate_excel(self, request: CatalogRequest) -> Path:
        """Génère un catalogue Excel"""
        df_data = []
        
        for product in request.products:
            row = {
                "SKU": product.sku,
                "Nom": product.name,
                "Catégorie": product.category,
                "Description": product.description,
            }
            
            if request.include_prices:
                row["Prix (€)"] = product.price
                row["Devise"] = product.currency
                row["Unité"] = product.unit
            
            if request.include_specs:
                row["Délai (jours)"] = product.lead_time_days
                row["Qté min"] = product.min_order_qty
                if product.max_order_qty:
                    row["Qté max"] = product.max_order_qty
                
                for key, value in product.specifications.items():
                    row[f"Spec: {key}"] = value
            
            row["En stock"] = "Oui" if product.in_stock else "Non"
            row["Certifications"] = ", ".join(product.certifications) if product.certifications else ""
            row["Tags"] = ", ".join(product.tags) if product.tags else ""
            
            df_data.append(row)
        
        df = pd.DataFrame(df_data)
        
        # Trier
        if request.sort_by in df.columns or request.sort_by == 'name':
            sort_col = 'Nom' if request.sort_by == 'name' else request.sort_by
            if sort_col in df.columns:
                df = df.sort_values(sort_col)
        
        filename = f"Catalogue_{request.catalog_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        filepath = settings.output_dir / filename
        
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            # Feuille principale
            df.to_excel(writer, sheet_name='Produits', index=False)
            
            # Feuille par catégorie
            if request.group_by_category:
                for category in df['Catégorie'].unique():
                    cat_df = df[df['Catégorie'] == category]
                    sheet_name = category[:31]  # Limite Excel
                    cat_df.to_excel(writer, sheet_name=sheet_name, index=False)
            
            # Feuille résumé
            summary_data = {
                'Métrique': ['Total produits', 'Catégories', 'Prix moyen', 'Prix min', 'Prix max'],
                'Valeur': [
                    len(df),
                    df['Catégorie'].nunique(),
                    f"{df['Prix (€)'].mean():.2f} €" if 'Prix (€)' in df.columns else 'N/A',
                    f"{df['Prix (€)'].min():.2f} €" if 'Prix (€)' in df.columns else 'N/A',
                    f"{df['Prix (€)'].max():.2f} €" if 'Prix (€)' in df.columns else 'N/A'
                ]
            }
            pd.DataFrame(summary_data).to_excel(writer, sheet_name='Résumé', index=False)
            
            # Formater les colonnes
            for sheet in writer.sheets.values():
                for col in sheet.columns:
                    max_length = max(len(str(cell.value or "")) for cell in col)
                    sheet.column_dimensions[col[0].column_letter].width = min(50, max(12, max_length + 2))
        
        logger.info(f"Catalogue Excel généré: {filepath}")
        return filepath
    
    def _generate_json(self, request: CatalogRequest) -> Path:
        """Génère un catalogue JSON"""
        products_data = [p.model_dump() for p in request.products]
        
        # Grouper par catégorie si demandé
        if request.group_by_category:
            grouped = {}
            for p in products_data:
                cat = p['category']
                if cat not in grouped:
                    grouped[cat] = []
                grouped[cat].append(p)
            products_output = {"by_category": grouped, "all": products_data}
        else:
            products_output = products_data
        
        data = {
            "catalog_name": request.catalog_name,
            "generated_at": datetime.now().isoformat(),
            "generator": "RIBIF Group4 v2.0",
            "settings": {
                "include_prices": request.include_prices,
                "include_specs": request.include_specs,
                "group_by_category": request.group_by_category
            },
            "statistics": {
                "product_count": len(request.products),
                "category_count": len(set(p.category for p in request.products)),
                "avg_price": sum(p.price for p in request.products) / len(request.products) if request.products else 0
            },
            "products": products_output
        }
        
        filename = f"Catalogue_{request.catalog_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        filepath = settings.output_dir / filename
        
        filepath.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str), encoding='utf-8')
        
        logger.info(f"Catalogue JSON généré: {filepath}")
        return filepath
    
    def _generate_web_export(self, request: CatalogRequest) -> Path:
        """Génère un export web interactif (Jinja2)"""
        # Génère un package HTML + CSS + JS pour intégration web
        html_content = self.template_engine.render_html(request)
        
        # Ajouter des fonctionnalités interactives
        interactive_js = """
<script>
document.addEventListener('DOMContentLoaded', function() {
    // Filtrage
    const searchInput = document.createElement('input');
    searchInput.type = 'text';
    searchInput.placeholder = 'Rechercher...';
    searchInput.className = 'search-input';
    searchInput.style.cssText = 'width:100%;padding:12px;margin-bottom:20px;border:2px solid #ddd;border-radius:8px;font-size:16px;';
    
    const container = document.querySelector('.container');
    container.insertBefore(searchInput, container.firstChild.nextSibling);
    
    searchInput.addEventListener('input', function() {
        const query = this.value.toLowerCase();
        document.querySelectorAll('.product-card').forEach(card => {
            const text = card.textContent.toLowerCase();
            card.style.display = text.includes(query) ? 'block' : 'none';
        });
    });
});
</script>
        """
        
        html_content = html_content.replace('</body>', interactive_js + '</body>')
        
        filename = f"CatalogueWeb_{request.catalog_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        filepath = settings.output_dir / filename
        filepath.write_text(html_content, encoding='utf-8')
        
        logger.info(f"Catalogue Web généré: {filepath}")
        return filepath
