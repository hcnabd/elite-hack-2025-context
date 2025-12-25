"""
Module Business Plan - Générateur Excel
"""
from pathlib import Path
from datetime import datetime
from typing import List, Tuple

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.chart import BarChart, LineChart, PieChart, Reference
from openpyxl.utils.dataframe import dataframe_to_rows
from loguru import logger

from src.models import BusinessPlanRequest, BusinessPlanResult
from src.config import settings


class ExcelStyler:
    """Gestionnaire de styles Excel"""
    
    # Couleurs
    PRIMARY_COLOR = "1F4E79"
    SECONDARY_COLOR = "2E75B6"
    SUCCESS_COLOR = "00AA00"
    WARNING_COLOR = "FFA500"
    DANGER_COLOR = "FF0000"
    
    # Fills
    HEADER_FILL = PatternFill(start_color=PRIMARY_COLOR, end_color=PRIMARY_COLOR, fill_type="solid")
    SUBHEADER_FILL = PatternFill(start_color=SECONDARY_COLOR, end_color=SECONDARY_COLOR, fill_type="solid")
    
    # Fonts
    TITLE_FONT = Font(bold=True, size=18, color=PRIMARY_COLOR)
    HEADER_FONT = Font(bold=True, color="FFFFFF", size=12)
    SUBHEADER_FONT = Font(bold=True, size=14)
    BOLD_FONT = Font(bold=True)
    
    # Formats
    MONEY_FORMAT = '#,##0.00 €'
    PERCENT_FORMAT = '0.00%'
    NUMBER_FORMAT = '#,##0'
    
    # Borders
    THIN_BORDER = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    @classmethod
    def apply_header_style(cls, cell):
        """Applique le style d'en-tête"""
        cell.fill = cls.HEADER_FILL
        cell.font = cls.HEADER_FONT
        cell.alignment = Alignment(horizontal='center', vertical='center')
    
    @classmethod
    def apply_title_style(cls, cell):
        """Applique le style de titre"""
        cell.font = cls.TITLE_FONT
        cell.alignment = Alignment(horizontal='center')
    
    @classmethod
    def set_column_widths(cls, ws, widths: dict):
        """Définit les largeurs de colonnes"""
        for col, width in widths.items():
            ws.column_dimensions[col].width = width


class FinancialCalculator:
    """Calculateur financier"""
    
    @staticmethod
    def calculate_npv(cash_flows: List[float], discount_rate: float) -> float:
        """Calcule la VAN (NPV)"""
        return sum(cf / ((1 + discount_rate) ** i) for i, cf in enumerate(cash_flows))
    
    @staticmethod
    def calculate_irr(cash_flows: List[float], max_iter: int = 100, tolerance: float = 1e-7) -> float:
        """Calcule le TRI (IRR) par Newton-Raphson"""
        rate = 0.1
        for _ in range(max_iter):
            npv = sum(cf / ((1 + rate) ** i) for i, cf in enumerate(cash_flows))
            npv_deriv = sum(-i * cf / ((1 + rate) ** (i + 1)) for i, cf in enumerate(cash_flows))
            
            if abs(npv_deriv) < 1e-10:
                break
            
            new_rate = rate - npv / npv_deriv
            if abs(new_rate - rate) < tolerance:
                return new_rate
            rate = new_rate
        
        return rate
    
    @staticmethod
    def calculate_payback(cash_flows: List[float]) -> float:
        """Calcule le délai de récupération"""
        cumulative = 0
        for i, cf in enumerate(cash_flows):
            cumulative += cf
            if cumulative >= 0 and i > 0:
                prev_cumulative = cumulative - cf
                fraction = -prev_cumulative / cf if cf != 0 else 0
                return i - 1 + fraction
        return len(cash_flows)
    
    @staticmethod
    def calculate_profitability_index(npv: float, initial_investment: float) -> float:
        """Calcule l'indice de profitabilité"""
        if initial_investment == 0:
            return 0
        return 1 + (npv / abs(initial_investment))
    
    @staticmethod
    def calculate_breakeven(revenues: List[float], annual_costs: float, total_investment: float) -> int:
        """Calcule l'année du point mort"""
        cumulative = -total_investment
        for i, revenue in enumerate(revenues, 1):
            cumulative += revenue - annual_costs
            if cumulative >= 0:
                return i
        return len(revenues) + 1


class BusinessPlanGenerator:
    """Générateur de Business Plan Excel"""
    
    def __init__(self):
        self.styler = ExcelStyler()
        self.calculator = FinancialCalculator()
    
    def generate(self, request: BusinessPlanRequest) -> Tuple[Path, BusinessPlanResult]:
        """Génère le business plan complet"""
        logger.info(f"Génération Business Plan: {request.project_name}")
        
        wb = Workbook()
        
        # Créer les feuilles
        self._create_executive_summary(wb, request)
        self._create_investments_sheet(wb, request)
        self._create_financial_projections(wb, request)
        self._create_roi_analysis(wb, request)
        self._create_charts_sheet(wb, request)
        self._create_sensitivity_analysis(wb, request)
        
        # Supprimer la feuille par défaut
        if "Sheet" in wb.sheetnames:
            del wb["Sheet"]
        
        # Calculer les résultats
        result = self._calculate_results(request)
        
        # Sauvegarder
        filename = f"BusinessPlan_{request.project_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        filepath = settings.output_dir / filename
        wb.save(filepath)
        
        logger.info(f"Business Plan sauvegardé: {filepath}")
        return filepath, result
    
    def _calculate_results(self, request: BusinessPlanRequest) -> BusinessPlanResult:
        """Calcule les résultats financiers"""
        total_investment = sum(request.investments.values())
        annual_costs = sum(request.operating_costs.values())
        depreciation = total_investment / request.depreciation_years
        
        # Cash flows
        cash_flows = [-total_investment]
        for revenue in request.revenue_projections:
            ebit = revenue - annual_costs - depreciation
            tax = max(0, ebit * request.tax_rate)
            net_cf = ebit - tax + depreciation
            cash_flows.append(net_cf)
        
        # Calculs
        npv = self.calculator.calculate_npv(cash_flows, request.discount_rate)
        irr = self.calculator.calculate_irr(cash_flows)
        payback = self.calculator.calculate_payback(cash_flows)
        pi = self.calculator.calculate_profitability_index(npv, total_investment)
        breakeven = self.calculator.calculate_breakeven(
            request.revenue_projections, annual_costs, total_investment
        )
        
        # Recommandation
        if npv > 0 and irr > request.discount_rate:
            recommendation = "✅ PROJET RENTABLE - Investissement recommandé"
        elif npv > 0:
            recommendation = "⚠️ PROJET MARGINAL - Étudier alternatives"
        else:
            recommendation = "❌ PROJET NON RENTABLE - Non recommandé"
        
        # Cash flows cumulés
        cumulative = []
        total = 0
        for cf in cash_flows:
            total += cf
            cumulative.append(total)
        
        return BusinessPlanResult(
            npv=npv,
            irr=irr,
            payback_period=payback,
            profitability_index=pi,
            breakeven_year=breakeven,
            total_investment=total_investment,
            cumulative_cash_flows=cumulative,
            recommendation=recommendation
        )
    
    def _create_executive_summary(self, wb: Workbook, request: BusinessPlanRequest):
        """Crée la feuille résumé exécutif"""
        ws = wb.create_sheet("Résumé Exécutif", 0)
        
        # Titre
        ws.merge_cells('A1:F1')
        ws['A1'] = f"BUSINESS PLAN - {request.project_name.upper()}"
        ExcelStyler.apply_title_style(ws['A1'])
        
        ws['A3'] = f"Entreprise: {request.company_name}"
        ws['A4'] = f"Date: {datetime.now().strftime('%d/%m/%Y')}"
        
        # Résumé des investissements
        ws['A6'] = "RÉSUMÉ DES INVESTISSEMENTS"
        ws['A6'].font = ExcelStyler.SUBHEADER_FONT
        
        row = 7
        total_investment = 0
        for category, amount in request.investments.items():
            ws[f'A{row}'] = category.replace('_', ' ').title()
            ws[f'B{row}'] = amount
            ws[f'B{row}'].number_format = ExcelStyler.MONEY_FORMAT
            total_investment += amount
            row += 1
        
        ws[f'A{row}'] = "TOTAL INVESTISSEMENT"
        ws[f'A{row}'].font = ExcelStyler.BOLD_FONT
        ws[f'B{row}'] = total_investment
        ws[f'B{row}'].number_format = ExcelStyler.MONEY_FORMAT
        ws[f'B{row}'].font = ExcelStyler.BOLD_FONT
        
        # KPIs clés
        row += 2
        ws[f'A{row}'] = "INDICATEURS CLÉS"
        ws[f'A{row}'].font = ExcelStyler.SUBHEADER_FONT
        
        total_revenue_5y = sum(request.revenue_projections)
        annual_costs = sum(request.operating_costs.values())
        breakeven = self.calculator.calculate_breakeven(
            request.revenue_projections, annual_costs, total_investment
        )
        
        row += 1
        kpis = [
            ("Revenus cumulés (5 ans)", total_revenue_5y),
            ("Coûts opérationnels annuels", annual_costs),
            ("Point mort estimé", f"Année {breakeven}"),
        ]
        
        for label, value in kpis:
            ws[f'A{row}'] = label
            if isinstance(value, (int, float)):
                ws[f'B{row}'] = value
                ws[f'B{row}'].number_format = ExcelStyler.MONEY_FORMAT
            else:
                ws[f'B{row}'] = value
            row += 1
        
        ExcelStyler.set_column_widths(ws, {'A': 35, 'B': 20})
    
    def _create_investments_sheet(self, wb: Workbook, request: BusinessPlanRequest):
        """Crée la feuille des investissements"""
        ws = wb.create_sheet("Investissements")
        
        headers = ["Catégorie", "Montant (€)", "% du Total", "Amortissement/an"]
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            ExcelStyler.apply_header_style(cell)
        
        total = sum(request.investments.values())
        row = 2
        
        for category, amount in request.investments.items():
            ws.cell(row=row, column=1, value=category.replace('_', ' ').title())
            ws.cell(row=row, column=2, value=amount).number_format = ExcelStyler.MONEY_FORMAT
            ws.cell(row=row, column=3, value=amount/total if total > 0 else 0).number_format = ExcelStyler.PERCENT_FORMAT
            ws.cell(row=row, column=4, value=amount/request.depreciation_years).number_format = ExcelStyler.MONEY_FORMAT
            row += 1
        
        # Total
        ws.cell(row=row, column=1, value="TOTAL").font = ExcelStyler.BOLD_FONT
        ws.cell(row=row, column=2, value=total).number_format = ExcelStyler.MONEY_FORMAT
        ws.cell(row=row, column=2).font = ExcelStyler.BOLD_FONT
        ws.cell(row=row, column=3, value=1).number_format = ExcelStyler.PERCENT_FORMAT
        ws.cell(row=row, column=4, value=total/request.depreciation_years).number_format = ExcelStyler.MONEY_FORMAT
        
        ExcelStyler.set_column_widths(ws, {'A': 20, 'B': 20, 'C': 15, 'D': 20})
    
    def _create_financial_projections(self, wb: Workbook, request: BusinessPlanRequest):
        """Crée les projections financières"""
        ws = wb.create_sheet("Projections Financières")
        
        years = [f"Année {i+1}" for i in range(len(request.revenue_projections))]
        headers = ["Poste"] + years
        
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            ExcelStyler.apply_header_style(cell)
        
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
                ws.cell(row=row, column=col, value=value).number_format = ExcelStyler.MONEY_FORMAT
            row += 1
        
        # EBIT
        ws.cell(row=row, column=1, value="EBIT (Résultat opérationnel)")
        ws.cell(row=row, column=1).font = ExcelStyler.BOLD_FONT
        for col, revenue in enumerate(request.revenue_projections, 2):
            ebit = revenue - annual_costs - annual_depreciation
            ws.cell(row=row, column=col, value=ebit).number_format = ExcelStyler.MONEY_FORMAT
        row += 1
        
        # Impôts
        ws.cell(row=row, column=1, value="Impôts")
        for col, revenue in enumerate(request.revenue_projections, 2):
            ebit = revenue - annual_costs - annual_depreciation
            tax = max(0, ebit * request.tax_rate)
            ws.cell(row=row, column=col, value=tax).number_format = ExcelStyler.MONEY_FORMAT
        row += 1
        
        # Résultat net
        ws.cell(row=row, column=1, value="Résultat Net")
        ws.cell(row=row, column=1).font = ExcelStyler.BOLD_FONT
        for col, revenue in enumerate(request.revenue_projections, 2):
            ebit = revenue - annual_costs - annual_depreciation
            tax = max(0, ebit * request.tax_rate)
            net = ebit - tax
            cell = ws.cell(row=row, column=col, value=net)
            cell.number_format = ExcelStyler.MONEY_FORMAT
            cell.font = Font(bold=True, color=ExcelStyler.SUCCESS_COLOR if net > 0 else ExcelStyler.DANGER_COLOR)
        
        for i in range(len(headers)):
            ws.column_dimensions[chr(65 + i)].width = 18
    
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
            net = ebit - tax + annual_depreciation
            cash_flows.append(net)
        
        # Calculs
        npv = self.calculator.calculate_npv(cash_flows, request.discount_rate)
        irr = self.calculator.calculate_irr(cash_flows)
        payback = self.calculator.calculate_payback(cash_flows)
        pi = self.calculator.calculate_profitability_index(npv, total_investment)
        
        # Titre
        ws['A1'] = "ANALYSE DE RENTABILITÉ"
        ws['A1'].font = Font(bold=True, size=16)
        
        results = [
            ("Investissement total", total_investment, ExcelStyler.MONEY_FORMAT),
            ("Taux d'actualisation", request.discount_rate, ExcelStyler.PERCENT_FORMAT),
            ("VAN (Valeur Actuelle Nette)", npv, ExcelStyler.MONEY_FORMAT),
            ("TRI (Taux de Rendement Interne)", irr, ExcelStyler.PERCENT_FORMAT),
            ("Indice de Profitabilité", pi, "0.00"),
            ("Délai de récupération", f"{payback:.1f} ans", None),
        ]
        
        row = 3
        for label, value, fmt in results:
            ws[f'A{row}'] = label
            ws[f'A{row}'].font = ExcelStyler.BOLD_FONT
            cell = ws[f'B{row}']
            cell.value = value
            if fmt:
                cell.number_format = fmt
            row += 1
        
        # Recommandation
        row += 1
        ws[f'A{row}'] = "RECOMMANDATION:"
        ws[f'A{row}'].font = Font(bold=True, size=14)
        row += 1
        
        if npv > 0 and irr > request.discount_rate:
            decision = "✅ PROJET RENTABLE - Investissement recommandé"
            color = ExcelStyler.SUCCESS_COLOR
        elif npv > 0:
            decision = "⚠️ PROJET MARGINAL - Étudier alternatives"
            color = ExcelStyler.WARNING_COLOR
        else:
            decision = "❌ PROJET NON RENTABLE - Non recommandé"
            color = ExcelStyler.DANGER_COLOR
        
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
            ExcelStyler.apply_header_style(cell)
        
        row += 1
        cumulative = 0
        for i, cf in enumerate(cash_flows):
            discounted = cf / ((1 + request.discount_rate) ** i)
            cumulative += discounted
            
            ws.cell(row=row, column=1, value=f"Année {i}" if i > 0 else "Initial")
            ws.cell(row=row, column=2, value=cf).number_format = ExcelStyler.MONEY_FORMAT
            ws.cell(row=row, column=3, value=discounted).number_format = ExcelStyler.MONEY_FORMAT
            ws.cell(row=row, column=4, value=cumulative).number_format = ExcelStyler.MONEY_FORMAT
            row += 1
        
        ExcelStyler.set_column_widths(ws, {'A': 35, 'B': 22, 'C': 22, 'D': 22})
    
    def _create_charts_sheet(self, wb: Workbook, request: BusinessPlanRequest):
        """Crée les graphiques"""
        ws = wb.create_sheet("Graphiques")
        
        years = [f"Année {i+1}" for i in range(len(request.revenue_projections))]
        annual_costs = sum(request.operating_costs.values())
        
        # Données revenus vs coûts
        ws['A1'] = "Période"
        ws['B1'] = "Revenus"
        ws['C1'] = "Coûts"
        
        for i, (year, rev) in enumerate(zip(years, request.revenue_projections), 2):
            ws[f'A{i}'] = year
            ws[f'B{i}'] = rev
            ws[f'C{i}'] = annual_costs
        
        # Graphique barres
        chart1 = BarChart()
        chart1.type = "col"
        chart1.title = "Revenus vs Coûts par Année"
        chart1.y_axis.title = "Montant (€)"
        chart1.x_axis.title = "Année"
        
        data = Reference(ws, min_col=2, min_row=1, max_col=3, max_row=len(years)+1)
        cats = Reference(ws, min_col=1, min_row=2, max_row=len(years)+1)
        chart1.add_data(data, titles_from_data=True)
        chart1.set_categories(cats)
        ws.add_chart(chart1, "E2")
        
        # Données investissements
        row = 10
        ws[f'A{row}'] = "Catégorie"
        ws[f'B{row}'] = "Montant"
        
        for i, (cat, amount) in enumerate(request.investments.items(), row+1):
            ws[f'A{i}'] = cat.replace('_', ' ').title()
            ws[f'B{i}'] = amount
        
        # Pie chart
        chart2 = PieChart()
        chart2.title = "Répartition des Investissements"
        
        data = Reference(ws, min_col=2, min_row=row, max_row=row+len(request.investments))
        cats = Reference(ws, min_col=1, min_row=row+1, max_row=row+len(request.investments))
        chart2.add_data(data, titles_from_data=True)
        chart2.set_categories(cats)
        ws.add_chart(chart2, "E18")
    
    def _create_sensitivity_analysis(self, wb: Workbook, request: BusinessPlanRequest):
        """Crée l'analyse de sensibilité"""
        ws = wb.create_sheet("Analyse Sensibilité")
        
        ws['A1'] = "ANALYSE DE SENSIBILITÉ"
        ws['A1'].font = Font(bold=True, size=16)
        
        # Variation des revenus
        ws['A3'] = "Impact variation revenus sur VAN"
        ws['A3'].font = ExcelStyler.SUBHEADER_FONT
        
        headers = ["Variation", "VAN", "TRI", "Impact"]
        for col, h in enumerate(headers, 1):
            cell = ws.cell(row=4, column=col, value=h)
            ExcelStyler.apply_header_style(cell)
        
        total_investment = sum(request.investments.values())
        annual_costs = sum(request.operating_costs.values())
        depreciation = total_investment / request.depreciation_years
        
        variations = [-0.20, -0.10, 0, 0.10, 0.20]
        base_npv = None
        
        row = 5
        for var in variations:
            adjusted_revenues = [r * (1 + var) for r in request.revenue_projections]
            
            cash_flows = [-total_investment]
            for rev in adjusted_revenues:
                ebit = rev - annual_costs - depreciation
                tax = max(0, ebit * request.tax_rate)
                cash_flows.append(ebit - tax + depreciation)
            
            npv = self.calculator.calculate_npv(cash_flows, request.discount_rate)
            irr = self.calculator.calculate_irr(cash_flows)
            
            if var == 0:
                base_npv = npv
            
            ws.cell(row=row, column=1, value=f"{var:+.0%}").number_format = ExcelStyler.PERCENT_FORMAT
            ws.cell(row=row, column=2, value=npv).number_format = ExcelStyler.MONEY_FORMAT
            ws.cell(row=row, column=3, value=irr).number_format = ExcelStyler.PERCENT_FORMAT
            
            if base_npv and base_npv != 0:
                impact = (npv - base_npv) / abs(base_npv)
                ws.cell(row=row, column=4, value=impact).number_format = ExcelStyler.PERCENT_FORMAT
            
            row += 1
        
        ExcelStyler.set_column_widths(ws, {'A': 15, 'B': 22, 'C': 15, 'D': 15})
