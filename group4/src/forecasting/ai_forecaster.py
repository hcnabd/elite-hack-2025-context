"""
Module de Prévision AI - Projections CapEx/OpEx
Compatible avec les approches Upmetrics AI / LivePlan AI
"""
import numpy as np
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from loguru import logger

from src.models import (
    BusinessPlanRequest, 
    AIForecastRequest, 
    ForecastMethod,
    RevenueStream,
    OperatingCostItem
)
from src.config import settings


@dataclass
class ForecastResult:
    """Résultat de prévision"""
    values: List[float]
    confidence_lower: List[float]
    confidence_upper: List[float]
    method: str
    confidence_score: float
    insights: List[str]


class AIForecaster:
    """
    Moteur de prévision AI pour projections financières
    
    Méthodes supportées:
    - LINEAR: Régression linéaire simple
    - EXPONENTIAL: Croissance exponentielle
    - AI_ASSISTED: Utilise OpenAI/LLM pour ajuster les prévisions
    - MONTE_CARLO: Simulation Monte Carlo pour analyse de risque
    """
    
    def __init__(self):
        self.ai_enabled = settings.ai_forecasting_enabled and settings.openai_api_key is not None
    
    def forecast_revenue(
        self, 
        request: AIForecastRequest,
        base_revenue: float,
        method: ForecastMethod = ForecastMethod.LINEAR
    ) -> ForecastResult:
        """Génère des prévisions de revenus"""
        logger.info(f"Génération prévisions revenus - Méthode: {method}")
        
        if method == ForecastMethod.LINEAR:
            return self._linear_forecast(base_revenue, request.projection_years)
        elif method == ForecastMethod.EXPONENTIAL:
            return self._exponential_forecast(base_revenue, request.projection_years)
        elif method == ForecastMethod.MONTE_CARLO:
            return self._monte_carlo_forecast(base_revenue, request.projection_years)
        elif method == ForecastMethod.AI_ASSISTED:
            return self._ai_assisted_forecast(request, base_revenue)
        else:
            return self._linear_forecast(base_revenue, request.projection_years)
    
    def _linear_forecast(self, base: float, years: int) -> ForecastResult:
        """Prévision linéaire avec taux de croissance décroissant"""
        growth_rates = [0.25, 0.20, 0.15, 0.12, 0.10, 0.08, 0.06]
        
        values = []
        current = base
        for i in range(years):
            rate = growth_rates[min(i, len(growth_rates) - 1)]
            current = current * (1 + rate)
            values.append(current)
        
        # Intervalles de confiance (±15%)
        confidence_lower = [v * 0.85 for v in values]
        confidence_upper = [v * 1.15 for v in values]
        
        return ForecastResult(
            values=values,
            confidence_lower=confidence_lower,
            confidence_upper=confidence_upper,
            method="linear",
            confidence_score=0.75,
            insights=[
                "Croissance linéaire basée sur taux décroissants",
                f"Taux initial: {growth_rates[0]:.0%}",
                f"Revenu projeté année {years}: {values[-1]:,.0f} €"
            ]
        )
    
    def _exponential_forecast(self, base: float, years: int) -> ForecastResult:
        """Prévision exponentielle"""
        growth_rate = 0.15  # 15% constant
        decay_rate = 0.02   # Décroissance du taux
        
        values = []
        current = base
        current_rate = growth_rate
        
        for i in range(years):
            current = current * (1 + current_rate)
            values.append(current)
            current_rate = max(0.05, current_rate - decay_rate)
        
        # Intervalles de confiance (±20% car plus risqué)
        confidence_lower = [v * 0.80 for v in values]
        confidence_upper = [v * 1.20 for v in values]
        
        return ForecastResult(
            values=values,
            confidence_lower=confidence_lower,
            confidence_upper=confidence_upper,
            method="exponential",
            confidence_score=0.65,
            insights=[
                "Modèle de croissance exponentielle avec décroissance",
                f"Taux initial: {growth_rate:.0%}",
                "Risque plus élevé sur les années tardives"
            ]
        )
    
    def _monte_carlo_forecast(
        self, 
        base: float, 
        years: int,
        simulations: int = 1000
    ) -> ForecastResult:
        """Simulation Monte Carlo"""
        # Paramètres de distribution
        mean_growth = 0.15
        std_growth = 0.08
        
        all_simulations = np.zeros((simulations, years))
        
        for sim in range(simulations):
            current = base
            for year in range(years):
                # Taux de croissance aléatoire (distribution normale)
                rate = np.random.normal(mean_growth - year * 0.02, std_growth)
                rate = max(-0.10, min(0.40, rate))  # Borner entre -10% et +40%
                current = current * (1 + rate)
                all_simulations[sim, year] = current
        
        # Statistiques
        values = list(np.median(all_simulations, axis=0))
        confidence_lower = list(np.percentile(all_simulations, 10, axis=0))
        confidence_upper = list(np.percentile(all_simulations, 90, axis=0))
        
        # Probabilité de rentabilité
        positive_outcomes = np.sum(all_simulations[:, -1] > base * 1.5) / simulations
        
        return ForecastResult(
            values=values,
            confidence_lower=confidence_lower,
            confidence_upper=confidence_upper,
            method="monte_carlo",
            confidence_score=0.85,
            insights=[
                f"Basé sur {simulations} simulations Monte Carlo",
                f"Croissance moyenne: {mean_growth:.0%} (σ={std_growth:.0%})",
                f"Probabilité ROI > 50%: {positive_outcomes:.0%}",
                "Intervalles de confiance à 80%"
            ]
        )
    
    def _ai_assisted_forecast(
        self, 
        request: AIForecastRequest,
        base_revenue: float
    ) -> ForecastResult:
        """Prévision assistée par AI"""
        if not self.ai_enabled:
            logger.warning("AI non configurée, fallback sur Monte Carlo")
            return self._monte_carlo_forecast(base_revenue, request.projection_years)
        
        try:
            # Ici, intégration avec OpenAI ou autre LLM
            # Pour l'instant, utilise Monte Carlo avec ajustements sectoriels
            
            sector_adjustments = {
                "manufacturing": 1.0,
                "technology": 1.2,
                "retail": 0.9,
                "services": 1.1,
                "construction": 0.95
            }
            
            market_adjustments = {
                "growing": 1.15,
                "stable": 1.0,
                "declining": 0.85
            }
            
            sector_factor = sector_adjustments.get(request.industry_sector, 1.0)
            market_factor = market_adjustments.get(request.market_conditions, 1.0)
            
            # Monte Carlo ajusté
            base_result = self._monte_carlo_forecast(
                base_revenue * sector_factor * market_factor,
                request.projection_years
            )
            
            # Ajouter insights AI
            base_result.insights.extend([
                f"Ajustement sectoriel ({request.industry_sector}): {sector_factor:.0%}",
                f"Conditions marché ({request.market_conditions}): {market_factor:.0%}",
                "Prévisions optimisées par analyse sectorielle"
            ])
            base_result.method = "ai_assisted"
            
            return base_result
            
        except Exception as e:
            logger.error(f"Erreur AI forecasting: {e}")
            return self._monte_carlo_forecast(base_revenue, request.projection_years)
    
    def forecast_operating_costs(
        self,
        base_costs: Dict[str, float],
        years: int,
        inflation_rate: float = 0.02
    ) -> Dict[str, List[float]]:
        """Prévision des coûts opérationnels avec inflation"""
        result = {}
        
        cost_growth_rates = {
            "salaries": 0.03,      # Croissance salariale
            "maintenance": 0.02,  # Inflation
            "energy": 0.04,       # Volatilité énergie
            "materials": 0.03,    # Inflation matières
            "other": inflation_rate
        }
        
        for cost_name, base_amount in base_costs.items():
            growth = cost_growth_rates.get(cost_name, inflation_rate)
            projections = []
            current = base_amount
            
            for _ in range(years):
                current = current * (1 + growth)
                projections.append(current)
            
            result[cost_name] = projections
        
        return result
    
    def calculate_capex_schedule(
        self,
        investments: Dict[str, float],
        depreciation_years: int = 5,
        method: str = "linear"
    ) -> Dict[str, Dict]:
        """Calcule le calendrier d'amortissement CapEx"""
        schedule = {}
        
        for item, amount in investments.items():
            if method == "linear":
                annual_depreciation = amount / depreciation_years
                depreciation_schedule = [annual_depreciation] * depreciation_years
            else:  # declining balance
                rate = 2 / depreciation_years  # Double declining
                remaining = amount
                depreciation_schedule = []
                for _ in range(depreciation_years):
                    dep = remaining * rate
                    depreciation_schedule.append(dep)
                    remaining -= dep
            
            schedule[item] = {
                "initial_value": amount,
                "depreciation_years": depreciation_years,
                "method": method,
                "annual_depreciation": depreciation_schedule,
                "book_value": [amount - sum(depreciation_schedule[:i+1]) for i in range(depreciation_years)]
            }
        
        return schedule
    
    def generate_andi_aapi_projections(
        self,
        request: BusinessPlanRequest
    ) -> Dict:
        """
        Génère les projections au format ANDI/AAPI (Algérie)
        pour les dossiers d'investissement
        """
        total_investment = sum(request.investments.values())
        years = len(request.revenue_projections)
        
        # Prévisions
        revenue_forecast = self.forecast_revenue(
            AIForecastRequest(projection_years=years),
            request.revenue_projections[0] if request.revenue_projections else 100000,
            request.forecast_method
        )
        
        cost_projections = self.forecast_operating_costs(
            request.operating_costs,
            years
        )
        
        capex_schedule = self.calculate_capex_schedule(
            request.investments,
            request.depreciation_years
        )
        
        # Calcul emplois
        estimated_jobs = int(total_investment / 100000)  # Approximation
        
        return {
            "projet": {
                "nom": request.project_name,
                "entreprise": request.company_name,
                "secteur": "Industrie manufacturière",
                "localisation": "Algérie"
            },
            "investissement": {
                "total": total_investment,
                "detail": request.investments,
                "amortissement": capex_schedule
            },
            "projections_revenus": {
                "valeurs": revenue_forecast.values,
                "confiance_basse": revenue_forecast.confidence_lower,
                "confiance_haute": revenue_forecast.confidence_upper,
                "methode": revenue_forecast.method
            },
            "projections_couts": cost_projections,
            "emplois_crees": {
                "directs": estimated_jobs,
                "indirects": int(estimated_jobs * 1.5)
            },
            "impact_economique": {
                "contribution_pib": total_investment * 0.002,  # Estimation
                "taxes_estimees": sum(revenue_forecast.values) * request.tax_rate
            },
            "insights_ai": revenue_forecast.insights,
            "score_confiance": revenue_forecast.confidence_score
        }
