"""
===========================================
GROUPE 4 : Business et Catalogue
Module 7 : Génération Business Plan Excel
Module 9 : Catalogue Produits Multi-format
===========================================
"""

import os
import io
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime
from enum import Enum

import pandas as pd
import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.chart import BarChart, LineChart, PieChart, Reference
from openpyxl.utils.dataframe import dataframe_to_rows
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')
from jinja2 import Environment, FileSystemLoader, select_autoescape

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from loguru import logger

# ===========================================
# Configuration
# ===========================================
app = FastAPI(
    title="RIBIF - Module Business & Catalogue",
    description="Génération Business Plan et Catalogues",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATA_DIR = Path("/app/data")
OUTPUT_DIR = Path("/app/output")
TEMPLATES_DIR = Path("/app/templates")

for d in [DATA_DIR, OUTPUT_DIR, TEMPLATES_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# Configuration Jinja2
jinja_env = Environment(
    loader=FileSystemLoader(TEMPLATES_DIR),
    autoescape=select_autoescape(['html', 'xml'])
)

# ===========================================
# Modèles Pydantic
# ===========================================
class InvestmentCategory(str, Enum):
    EQUIPMENT = "equipment"
    INSTALLATION = "installation"
    TRAINING = "training"
    SOFTWARE = "software"
    OTHER = "other"

class BusinessPlanRequest(BaseModel):
    """Requête de génération Business Plan"""
    project_name: str
    company_name: str = "RIBIF Industries"
    
    # Investissements
    investments: Dict[str, float] = Field(
        default_factory=lambda: {
            "equipment": 500000,
            "installation": 50000,
            "training": 20000,
            "software": 30000
        }
    )
    
    # Revenus projetés (par année)
    revenue_projections: List[float] = [200000, 350000, 500000, 650000, 800000]
    
    # Coûts opérationnels annuels
    operating_costs: Dict[str, float] = Field(
        default_factory=lambda: {
            "salaries": 150000,
            "maintenance": 25000,
            "energy": 15000,
            "materials": 50000,
            "other": 10000
        }
    )
    
    # Paramètres financiers
    discount_rate: float = 0.08
    tax_rate: float = 0.25
    depreciation_years: int = 5

class CatalogFormat(str, Enum):
    HTML = "html"
    PDF = "pdf"
    EXCEL = "excel"
    JSON = "json"

class ProductEntry(BaseModel):
    """Entrée produit pour le catalogue"""
    sku: str
    name: str
    category: str
    description: str = ""
    price: float
    unit: str = "pièce"
    lead_time_days: int = 7
    min_order_qty: int = 1
    specifications: Dict[str, Any] = {}
    image_url: Optional[str] = None

class CatalogRequest(BaseModel):
    """Requête de génération de catalogue"""
    catalog_name: str
    products: List[ProductEntry]
    format: CatalogFormat = CatalogFormat.HTML
    include_prices: bool = True
    include_specs: bool = True
    company_logo_url: Optional[str] = None

class GenerationResult(BaseModel):
    """Résultat de génération"""
    filename: str
    filepath: str
    format: str
    size_bytes: int
    created_at: str
    metadata: Dict[str, Any] = {}

# ===========================================
# Module 7 : Business Plan Generator
# ===========================================
class BusinessPlanGenerator:
    """Générateur de Business Plan Excel"""
    
    # Styles Excel
    HEADER_FILL = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    HEADER_FONT = Font(bold=True, color="FFFFFF", size=12)
    MONEY_FORMAT = '#,##0.00 €'
    PERCENT_FORMAT = '0.00%'
    
    def generate(self, request: BusinessPlanRequest) -> Path:
        """Génère le business plan complet"""
        logger.info(f"Génération Business Plan: {request.project_name}")
        
        wb = Workbook()
        
        # Feuille 1: Résumé Exécutif
        self._create_executive_summary(wb, request)
        
        # Feuille 2: Investissements
        self._create_investments_sheet(wb, request)
        
        # Feuille 3: Projections Financières
        self._create_financial_projections(wb, request)
        
        # Feuille 4: Analyse ROI
        self._create_roi_analysis(wb, request)
        
        # Feuille 5: Graphiques
        self._create_charts_sheet(wb, request)
        
        # Supprimer la feuille par défaut
        if "Sheet" in wb.sheetnames:
            del wb["Sheet"]
        
        # Sauvegarder
        filename = f"BusinessPlan_{request.project_name}_{datetime.now().strftime('%Y%m%d')}.xlsx"
        filepath = OUTPUT_DIR / filename
        wb.save(filepath)
        
        logger.info(f"Business Plan sauvegardé: {filepath}")
        return filepath
    
    def _create_executive_summary(self, wb: Workbook, request: BusinessPlanRequest):
        """Crée la feuille résumé exécutif"""
        ws = wb.create_sheet("Résumé Exécutif", 0)
        
        # En-tête
        ws.merge_cells('A1:F1')
        ws['A1'] = f"BUSINESS PLAN - {request.project_name.upper()}"
        ws['A1'].font = Font(bold=True, size=18, color="1F4E79")
        ws['A1'].alignment = Alignment(horizontal='center')
        
        ws['A3'] = f"Entreprise: {request.company_name}"
        ws['A4'] = f"Date: {datetime.now().strftime('%d/%m/%Y')}"
        
        # Résumé des investissements
        ws['A6'] = "RÉSUMÉ DES INVESTISSEMENTS"
        ws['A6'].font = Font(bold=True, size=14)
        
        row = 7
        total_investment = 0
        for category, amount in request.investments.items():
            ws[f'A{row}'] = category.replace('_', ' ').title()
            ws[f'B{row}'] = amount
            ws[f'B{row}'].number_format = self.MONEY_FORMAT
            total_investment += amount
            row += 1
        
        ws[f'A{row}'] = "TOTAL INVESTISSEMENT"
        ws[f'A{row}'].font = Font(bold=True)
        ws[f'B{row}'] = total_investment
        ws[f'B{row}'].number_format = self.MONEY_FORMAT
        ws[f'B{row}'].font = Font(bold=True)
        
        # KPIs clés
        row += 2
        ws[f'A{row}'] = "INDICATEURS CLÉS"
        ws[f'A{row}'].font = Font(bold=True, size=14)
        
        # Calculs rapides
        total_revenue_5y = sum(request.revenue_projections)
        annual_costs = sum(request.operating_costs.values())
        
        row += 1
        kpis = [
            ("Revenus cumulés (5 ans)", total_revenue_5y),
            ("Coûts opérationnels annuels", annual_costs),
            ("Point mort estimé", f"Année {self._calculate_breakeven(request)}"),
        ]
        
        for label, value in kpis:
            ws[f'A{row}'] = label
            if isinstance(value, (int, float)):
                ws[f'B{row}'] = value
                ws[f'B{row}'].number_format = self.MONEY_FORMAT
            else:
                ws[f'B{row}'] = value
            row += 1
        
        # Ajuster les colonnes
        ws.column_dimensions['A'].width = 35
        ws.column_dimensions['B'].width = 20
    
    def _create_investments_sheet(self, wb: Workbook, request: BusinessPlanRequest):
        """Crée la feuille des investissements"""
        ws = wb.create_sheet("Investissements")
        
        headers = ["Catégorie", "Montant (€)", "% du Total", "Amortissement/an"]
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.fill = self.HEADER_FILL
            cell.font = self.HEADER_FONT
        
        total = sum(request.investments.values())
        row = 2
        
        for category, amount in request.investments.items():
            ws.cell(row=row, column=1, value=category.replace('_', ' ').title())
            ws.cell(row=row, column=2, value=amount).number_format = self.MONEY_FORMAT
            ws.cell(row=row, column=3, value=amount/total).number_format = self.PERCENT_FORMAT
            ws.cell(row=row, column=4, value=amount/request.depreciation_years).number_format = self.MONEY_FORMAT
            row += 1
        
        # Total
        ws.cell(row=row, column=1, value="TOTAL").font = Font(bold=True)
        ws.cell(row=row, column=2, value=total).number_format = self.MONEY_FORMAT
        ws.cell(row=row, column=2).font = Font(bold=True)
        ws.cell(row=row, column=3, value=1).number_format = self.PERCENT_FORMAT
        ws.cell(row=row, column=4, value=total/request.depreciation_years).number_format = self.MONEY_FORMAT
        
        # Ajuster colonnes
        for col in ['A', 'B', 'C', 'D']:
            ws.column_dimensions[col].width = 20
    
    def _create_financial_projections(self, wb: Workbook, request: BusinessPlanRequest):
        """Crée les projections financières sur 5 ans"""
        ws = wb.create_sheet("Projections Financières")
        
        years = [f"Année {i+1}" for i in range(len(request.revenue_projections))]
        headers = ["Poste"] + years
        
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.fill = self.HEADER_FILL
            cell.font = self.HEADER_FONT
        
        total_investment = sum(request.investments.values())
        annual_depreciation = total_investment / request.depreciation_years
        annual_costs = sum(request.operating_costs.values())
        
        # Lignes de données
        data_rows = [
            ("Revenus", request.revenue_projections),
            ("Coûts opérationnels", [annual_costs] * len(years)),
            ("Amortissements", [annual_depreciation] * len(years)),
        ]
        
        row = 2
        for label, values in data_rows:
            ws.cell(row=row, column=1, value=label)
            for col, value in enumerate(values, 2):
                ws.cell(row=row, column=col, value=value).number_format = self.MONEY_FORMAT
            row += 1
        
        # EBIT
        ws.cell(row=row, column=1, value="EBIT (Résultat opérationnel)")
        ws.cell(row=row, column=1).font = Font(bold=True)
        for col, revenue in enumerate(request.revenue_projections, 2):
            ebit = revenue - annual_costs - annual_depreciation
            ws.cell(row=row, column=col, value=ebit).number_format = self.MONEY_FORMAT
        row += 1
        
        # Impôts
        ws.cell(row=row, column=1, value="Impôts")
        for col, revenue in enumerate(request.revenue_projections, 2):
            ebit = revenue - annual_costs - annual_depreciation
            tax = max(0, ebit * request.tax_rate)
            ws.cell(row=row, column=col, value=tax).number_format = self.MONEY_FORMAT
        row += 1
        
        # Résultat net
        ws.cell(row=row, column=1, value="Résultat Net")
        ws.cell(row=row, column=1).font = Font(bold=True)
        for col, revenue in enumerate(request.revenue_projections, 2):
            ebit = revenue - annual_costs - annual_depreciation
            tax = max(0, ebit * request.tax_rate)
            net = ebit - tax
            cell = ws.cell(row=row, column=col, value=net)
            cell.number_format = self.MONEY_FORMAT
            cell.font = Font(bold=True, color="00FF00" if net > 0 else "FF0000")
        
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = 18
    
    def _create_roi_analysis(self, wb: Workbook, request: BusinessPlanRequest):
        """Crée l'analyse ROI et VAN"""
        ws = wb.create_sheet("Analyse ROI")
        
        total_investment = sum(request.investments.values())
        annual_costs = sum(request.operating_costs.values())
        annual_depreciation = total_investment / request.depreciation_years
        
        # Calcul des cash flows
        cash_flows = [-total_investment]
        for revenue in request.revenue_projections:
            ebit = revenue - annual_costs - annual_depreciation
            tax = max(0, ebit * request.tax_rate)
            net = ebit - tax + annual_depreciation  # Add back depreciation
            cash_flows.append(net)
        
        # VAN (NPV)
        npv = sum(cf / ((1 + request.discount_rate) ** i) for i, cf in enumerate(cash_flows))
        
        # TRI (IRR) - approximation
        irr = self._calculate_irr(cash_flows)
        
        # Payback
        payback = self._calculate_payback(cash_flows)
        
        # Afficher les résultats
        ws['A1'] = "ANALYSE DE RENTABILITÉ"
        ws['A1'].font = Font(bold=True, size=16)
        
        results = [
            ("Investissement total", total_investment, self.MONEY_FORMAT),
            ("Taux d'actualisation", request.discount_rate, self.PERCENT_FORMAT),
            ("VAN (Valeur Actuelle Nette)", npv, self.MONEY_FORMAT),
            ("TRI (Taux de Rendement Interne)", irr, self.PERCENT_FORMAT),
            ("Délai de récupération", f"{payback:.1f} ans", None),
        ]
        
        row = 3
        for label, value, fmt in results:
            ws[f'A{row}'] = label
            ws[f'A{row}'].font = Font(bold=True)
            cell = ws[f'B{row}']
            cell.value = value
            if fmt:
                cell.number_format = fmt
            row += 1
        
        # Décision
        row += 1
        ws[f'A{row}'] = "RECOMMANDATION:"
        ws[f'A{row}'].font = Font(bold=True, size=14)
        row += 1
        
        if npv > 0 and irr > request.discount_rate:
            decision = "✅ PROJET RENTABLE - Investissement recommandé"
            color = "00AA00"
        elif npv > 0:
            decision = "⚠️ PROJET MARGINAL - Étudier alternatives"
            color = "FFA500"
        else:
            decision = "❌ PROJET NON RENTABLE - Non recommandé"
            color = "FF0000"
        
        ws[f'A{row}'] = decision
        ws[f'A{row}'].font = Font(bold=True, color=color, size=12)
        
        # Cash flows détaillés
        row += 3
        ws[f'A{row}'] = "CASH FLOWS DÉTAILLÉS"
        ws[f'A{row}'].font = Font(bold=True, size=14)
        
        row += 1
        headers = ["Période", "Cash Flow", "Cash Flow Actualisé", "Cumulé"]
        for col, h in enumerate(headers, 1):
            cell = ws.cell(row=row, column=col, value=h)
            cell.fill = self.HEADER_FILL
            cell.font = self.HEADER_FONT
        
        row += 1
        cumulative = 0
        for i, cf in enumerate(cash_flows):
            discounted = cf / ((1 + request.discount_rate) ** i)
            cumulative += discounted
            
            ws.cell(row=row, column=1, value=f"Année {i}" if i > 0 else "Initial")
            ws.cell(row=row, column=2, value=cf).number_format = self.MONEY_FORMAT
            ws.cell(row=row, column=3, value=discounted).number_format = self.MONEY_FORMAT
            ws.cell(row=row, column=4, value=cumulative).number_format = self.MONEY_FORMAT
            row += 1
        
        for col in ['A', 'B', 'C', 'D']:
            ws.column_dimensions[col].width = 22
    
    def _create_charts_sheet(self, wb: Workbook, request: BusinessPlanRequest):
        """Crée les graphiques"""
        ws = wb.create_sheet("Graphiques")
        
        # Données pour les graphiques
        years = [f"Année {i+1}" for i in range(len(request.revenue_projections))]
        
        # Données revenus
        ws['A1'] = "Période"
        ws['B1'] = "Revenus"
        ws['C1'] = "Coûts"
        
        annual_costs = sum(request.operating_costs.values())
        
        for i, (year, rev) in enumerate(zip(years, request.revenue_projections), 2):
            ws[f'A{i}'] = year
            ws[f'B{i}'] = rev
            ws[f'C{i}'] = annual_costs
        
        # Graphique barres revenus vs coûts
        chart1 = BarChart()
        chart1.type = "col"
        chart1.title = "Revenus vs Coûts par Année"
        chart1.y_axis.title = "Montant (€)"
        chart1.x_axis.title = "Année"
        
        data = Reference(ws, min_col=2, min_row=1, max_col=3, max_row=len(years)+1)
        cats = Reference(ws, min_col=1, min_row=2, max_row=len(years)+1)
        chart1.add_data(data, titles_from_data=True)
        chart1.set_categories(cats)
        chart1.shape = 4
        ws.add_chart(chart1, "E2")
        
        # Données investissements (pour pie chart)
        row = 10
        ws[f'A{row}'] = "Catégorie"
        ws[f'B{row}'] = "Montant"
        
        for i, (cat, amount) in enumerate(request.investments.items(), row+1):
            ws[f'A{i}'] = cat.replace('_', ' ').title()
            ws[f'B{i}'] = amount
        
        # Pie chart investissements
        chart2 = PieChart()
        chart2.title = "Répartition des Investissements"
        
        data = Reference(ws, min_col=2, min_row=row, max_row=row+len(request.investments))
        cats = Reference(ws, min_col=1, min_row=row+1, max_row=row+len(request.investments))
        chart2.add_data(data, titles_from_data=True)
        chart2.set_categories(cats)
        ws.add_chart(chart2, "E18")
    
    def _calculate_breakeven(self, request: BusinessPlanRequest) -> int:
        """Calcule l'année du point mort"""
        total_investment = sum(request.investments.values())
        annual_costs = sum(request.operating_costs.values())
        
        cumulative = -total_investment
        for i, revenue in enumerate(request.revenue_projections, 1):
            cumulative += revenue - annual_costs
            if cumulative >= 0:
                return i
        return len(request.revenue_projections) + 1
    
    def _calculate_irr(self, cash_flows: List[float], max_iter: int = 100) -> float:
        """Calcule le TRI par Newton-Raphson"""
        rate = 0.1
        for _ in range(max_iter):
            npv = sum(cf / ((1 + rate) ** i) for i, cf in enumerate(cash_flows))
            npv_deriv = sum(-i * cf / ((1 + rate) ** (i + 1)) for i, cf in enumerate(cash_flows))
            
            if abs(npv_deriv) < 1e-10:
                break
            
            new_rate = rate - npv / npv_deriv
            if abs(new_rate - rate) < 1e-7:
                return new_rate
            rate = new_rate
        
        return rate
    
    def _calculate_payback(self, cash_flows: List[float]) -> float:
        """Calcule le délai de récupération"""
        cumulative = 0
        for i, cf in enumerate(cash_flows):
            cumulative += cf
            if cumulative >= 0 and i > 0:
                # Interpolation linéaire
                prev_cumulative = cumulative - cf
                fraction = -prev_cumulative / cf
                return i - 1 + fraction
        return len(cash_flows)

# ===========================================
# Module 9 : Catalogue Generator
# ===========================================
class CatalogGenerator:
    """Générateur de catalogues multi-format"""
    
    def generate(self, request: CatalogRequest) -> Path:
        """Génère le catalogue dans le format demandé"""
        logger.info(f"Génération catalogue: {request.catalog_name} ({request.format})")
        
        if request.format == CatalogFormat.HTML:
            return self._generate_html(request)
        elif request.format == CatalogFormat.EXCEL:
            return self._generate_excel(request)
        elif request.format == CatalogFormat.JSON:
            return self._generate_json(request)
        elif request.format == CatalogFormat.PDF:
            return self._generate_pdf(request)
        else:
            raise ValueError(f"Format non supporté: {request.format}")
    
    def _generate_html(self, request: CatalogRequest) -> Path:
        """Génère un catalogue HTML"""
        html_content = self._render_html_template(request)
        
        filename = f"Catalogue_{request.catalog_name}_{datetime.now().strftime('%Y%m%d')}.html"
        filepath = OUTPUT_DIR / filename
        filepath.write_text(html_content, encoding='utf-8')
        
        return filepath
    
    def _render_html_template(self, request: CatalogRequest) -> str:
        """Rend le template HTML"""
        # Template inline (en production: fichier externe)
        template_str = """
<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ catalog_name }} - Catalogue Produits</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Segoe UI', Arial, sans-serif; background: #f5f5f5; }
        .header { background: linear-gradient(135deg, #1a237e, #283593); color: white; padding: 2rem; text-align: center; }
        .header h1 { font-size: 2.5rem; margin-bottom: 0.5rem; }
        .container { max-width: 1200px; margin: 2rem auto; padding: 0 1rem; }
        .products-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 1.5rem; }
        .product-card { background: white; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); overflow: hidden; transition: transform 0.3s; }
        .product-card:hover { transform: translateY(-5px); }
        .product-image { height: 200px; background: #e0e0e0; display: flex; align-items: center; justify-content: center; }
        .product-image img { max-height: 100%; max-width: 100%; object-fit: cover; }
        .product-info { padding: 1.5rem; }
        .product-category { color: #666; font-size: 0.85rem; text-transform: uppercase; letter-spacing: 1px; }
        .product-name { font-size: 1.25rem; margin: 0.5rem 0; color: #1a237e; }
        .product-description { color: #555; font-size: 0.9rem; margin-bottom: 1rem; }
        .product-price { font-size: 1.5rem; font-weight: bold; color: #2e7d32; }
        .product-specs { margin-top: 1rem; padding-top: 1rem; border-top: 1px solid #eee; }
        .spec-item { display: flex; justify-content: space-between; padding: 0.3rem 0; font-size: 0.85rem; }
        .spec-label { color: #666; }
        .footer { background: #1a237e; color: white; text-align: center; padding: 2rem; margin-top: 3rem; }
        @media print { .product-card { break-inside: avoid; } }
    </style>
</head>
<body>
    <div class="header">
        <h1>{{ catalog_name }}</h1>
        <p>Catalogue Produits - {{ date }}</p>
    </div>
    
    <div class="container">
        <div class="products-grid">
            {% for product in products %}
            <div class="product-card">
                <div class="product-image">
                    {% if product.image_url %}
                    <img src="{{ product.image_url }}" alt="{{ product.name }}">
                    {% else %}
                    <span style="color: #999; font-size: 3rem;">📦</span>
                    {% endif %}
                </div>
                <div class="product-info">
                    <div class="product-category">{{ product.category }}</div>
                    <h3 class="product-name">{{ product.name }}</h3>
                    <p class="product-sku">Réf: {{ product.sku }}</p>
                    {% if product.description %}
                    <p class="product-description">{{ product.description }}</p>
                    {% endif %}
                    
                    {% if include_prices %}
                    <div class="product-price">{{ "%.2f"|format(product.price) }} € / {{ product.unit }}</div>
                    {% endif %}
                    
                    {% if include_specs and product.specifications %}
                    <div class="product-specs">
                        <div class="spec-item">
                            <span class="spec-label">Délai:</span>
                            <span>{{ product.lead_time_days }} jours</span>
                        </div>
                        <div class="spec-item">
                            <span class="spec-label">Qté min:</span>
                            <span>{{ product.min_order_qty }} {{ product.unit }}(s)</span>
                        </div>
                        {% for key, value in product.specifications.items() %}
                        <div class="spec-item">
                            <span class="spec-label">{{ key }}:</span>
                            <span>{{ value }}</span>
                        </div>
                        {% endfor %}
                    </div>
                    {% endif %}
                </div>
            </div>
            {% endfor %}
        </div>
    </div>
    
    <div class="footer">
        <p>© {{ year }} - Généré par RIBIF</p>
        <p>{{ products|length }} produits au catalogue</p>
    </div>
</body>
</html>
        """
        
        from jinja2 import Template
        template = Template(template_str)
        
        return template.render(
            catalog_name=request.catalog_name,
            products=[p.model_dump() for p in request.products],
            include_prices=request.include_prices,
            include_specs=request.include_specs,
            date=datetime.now().strftime("%d/%m/%Y"),
            year=datetime.now().year
        )
    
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
                row["Unité"] = product.unit
            
            if request.include_specs:
                row["Délai (jours)"] = product.lead_time_days
                row["Qté min"] = product.min_order_qty
                
                for key, value in product.specifications.items():
                    row[key] = value
            
            df_data.append(row)
        
        df = pd.DataFrame(df_data)
        
        filename = f"Catalogue_{request.catalog_name}_{datetime.now().strftime('%Y%m%d')}.xlsx"
        filepath = OUTPUT_DIR / filename
        
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Produits', index=False)
            
            # Formater
            ws = writer.sheets['Produits']
            for col in ws.columns:
                max_length = max(len(str(cell.value or "")) for cell in col)
                ws.column_dimensions[col[0].column_letter].width = min(50, max(12, max_length + 2))
        
        return filepath
    
    def _generate_json(self, request: CatalogRequest) -> Path:
        """Génère un catalogue JSON"""
        import json
        
        data = {
            "catalog_name": request.catalog_name,
            "generated_at": datetime.now().isoformat(),
            "product_count": len(request.products),
            "products": [p.model_dump() for p in request.products]
        }
        
        filename = f"Catalogue_{request.catalog_name}_{datetime.now().strftime('%Y%m%d')}.json"
        filepath = OUTPUT_DIR / filename
        
        filepath.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
        
        return filepath
    
    def _generate_pdf(self, request: CatalogRequest) -> Path:
        """Génère un catalogue PDF (via HTML)"""
        # Générer d'abord en HTML
        html_content = self._render_html_template(request)
        
        filename = f"Catalogue_{request.catalog_name}_{datetime.now().strftime('%Y%m%d')}.pdf"
        filepath = OUTPUT_DIR / filename
        
        # Utiliser WeasyPrint ou pdfkit
        try:
            import pdfkit
            pdfkit.from_string(html_content, str(filepath))
        except Exception as e:
            logger.warning(f"pdfkit non disponible, sauvegarde en HTML: {e}")
            filepath = filepath.with_suffix('.html')
            filepath.write_text(html_content, encoding='utf-8')
        
        return filepath

# ===========================================
# Instances globales
# ===========================================
bp_generator = BusinessPlanGenerator()
catalog_generator = CatalogGenerator()

# ===========================================
# Routes API
# ===========================================
@app.get("/")
async def root():
    """Route racine"""
    return {
        "service": "RIBIF Group 4 - Business & Catalogue",
        "modules": ["Module 7: Business Plan", "Module 9: Catalogue"],
        "status": "running",
        "version": "1.0.0"
    }

@app.get("/health")
async def health_check():
    """Healthcheck endpoint"""
    return {
        "status": "healthy",
        "output_dir_exists": OUTPUT_DIR.exists()
    }

@app.post("/business-plan/generate", response_model=GenerationResult)
async def generate_business_plan(request: BusinessPlanRequest):
    """Génère un Business Plan Excel"""
    try:
        filepath = bp_generator.generate(request)
        
        return GenerationResult(
            filename=filepath.name,
            filepath=str(filepath),
            format="xlsx",
            size_bytes=filepath.stat().st_size,
            created_at=datetime.now().isoformat(),
            metadata={
                "project_name": request.project_name,
                "total_investment": sum(request.investments.values()),
                "projection_years": len(request.revenue_projections)
            }
        )
    except Exception as e:
        logger.error(f"Erreur génération BP: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/catalog/generate", response_model=GenerationResult)
async def generate_catalog(request: CatalogRequest):
    """Génère un catalogue produits"""
    try:
        filepath = catalog_generator.generate(request)
        
        return GenerationResult(
            filename=filepath.name,
            filepath=str(filepath),
            format=request.format.value,
            size_bytes=filepath.stat().st_size,
            created_at=datetime.now().isoformat(),
            metadata={
                "catalog_name": request.catalog_name,
                "product_count": len(request.products),
                "include_prices": request.include_prices
            }
        )
    except Exception as e:
        logger.error(f"Erreur génération catalogue: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/download/{filename}")
async def download_file(filename: str):
    """Télécharge un fichier généré"""
    filepath = OUTPUT_DIR / filename
    
    if not filepath.exists():
        raise HTTPException(status_code=404, detail="Fichier non trouvé")
    
    return FileResponse(filepath, filename=filename)

@app.get("/files/list")
async def list_files():
    """Liste les fichiers générés"""
    files = []
    for f in OUTPUT_DIR.iterdir():
        if f.is_file():
            files.append({
                "name": f.name,
                "size": f.stat().st_size,
                "format": f.suffix,
                "modified": datetime.fromtimestamp(f.stat().st_mtime).isoformat()
            })
    return {"files": files}

# ===========================================
# Point d'entrée
# ===========================================
if __name__ == "__main__":
    import uvicorn
    
    logger.info("Démarrage du service Group 4 - Business & Catalogue")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8003,
        log_level="info"
    )
