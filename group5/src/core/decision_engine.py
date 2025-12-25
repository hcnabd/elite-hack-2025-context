"""
Core IA - Moteur de décision automatique
CERVEAU DIGITAL ALLO MAISON 5.0

Décision automatique matière/process sans intervention humaine (99% autonome)
"""
import os
import json
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from loguru import logger

# LangChain pour orchestration IA
try:
    from langchain.chat_models import ChatOpenAI
    from langchain.prompts import ChatPromptTemplate
    from langchain.chains import LLMChain
    from langchain.output_parsers import PydanticOutputParser
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False
    logger.warning("LangChain non disponible, mode fallback activé")

from models.orders import MaterialSpec, ProcessSpec, ProductionOrder
from config import SYSTEM_NAME, OPENAI_API_KEY, OPENAI_MODEL, FACTORY_ZONES, MATERIALS, PROCESSES, ATEX_TEMP_MAX, ATEX_PRESSURE_MAX, VIBRATION_ALERT_THRESHOLD, TCO_LIFETIME_YEARS, ENERGY_COST_PER_KWH, DATABASE_URL, MQTT_BROKER, MQTT_PORT, MQTT_TOPIC_PREFIX, DEBUG

class DecisionEngine:
    """
    Moteur de décision automatique IA
    - Analyse specs produit
    - Choix matière optimal
    - Sélection process
    - Validation automatique (sauf CEO pour stratégique)
    """
    
    def __init__(self):
        self.llm = None
        if LANGCHAIN_AVAILABLE and OPENAI_API_KEY:
            try:
                self.llm = ChatOpenAI(
                    model=OPENAI_MODEL,
                    temperature=0.1,
                    openai_api_key=OPENAI_API_KEY
                )
                logger.info("LLM initialisé avec GPT-4o")
            except Exception as e:
                logger.warning(f"Impossible d'initialiser LLM: {e}")
        
        # Base de connaissances matériaux
        self.material_knowledge = self._load_material_knowledge()
        self.process_rules = self._load_process_rules()
    
    def _load_material_knowledge(self) -> Dict[str, Any]:
        """Charge la base de connaissances matériaux"""
        return {
            "PU": {
                "name": "Polyuréthane",
                "applications": ["isolation", "joints", "roues", "revêtements"],
                "properties": {"density": 1.1, "shore": "60A-80D", "temp_max": 100},
                "compatible_processes": ["injection", "coulée", "RIM"],
                "cost_factor": 1.2
            },
            "POLYUREA": {
                "name": "Polyurée",
                "applications": ["revêtements", "étanchéité", "protection"],
                "properties": {"density": 1.05, "elongation": 400, "temp_max": 150},
                "compatible_processes": ["pulvérisation", "coulée"],
                "cost_factor": 1.5
            },
            "EPOXY": {
                "name": "Résine Époxy",
                "applications": ["composites", "adhésifs", "revêtements"],
                "properties": {"density": 1.2, "tensile": 60, "temp_max": 180},
                "compatible_processes": ["moulage", "infusion", "stratification"],
                "cost_factor": 1.8
            },
            "PP": {
                "name": "Polypropylène",
                "applications": ["emballage", "auto", "électroménager"],
                "properties": {"density": 0.9, "melt_temp": 160, "temp_max": 100},
                "compatible_processes": ["injection", "extrusion", "soufflage"],
                "cost_factor": 1.0
            },
            "PE": {
                "name": "Polyéthylène",
                "applications": ["films", "tuyaux", "réservoirs"],
                "properties": {"density": 0.95, "melt_temp": 130, "temp_max": 80},
                "compatible_processes": ["injection", "extrusion", "thermoformage", "rotomoulage"],
                "cost_factor": 0.9
            },
            "SBR": {
                "name": "SBR Recyclé",
                "applications": ["revêtements sol", "joints", "tapis"],
                "properties": {"density": 1.2, "shore": "50A-70A", "recycled": True},
                "compatible_processes": ["extrusion", "calandrage", "moulage"],
                "cost_factor": 0.6
            },
            "EPDM": {
                "name": "EPDM Recyclé",
                "applications": ["joints auto", "toiture", "isolation"],
                "properties": {"density": 1.15, "shore": "40A-80A", "temp_max": 150, "recycled": True},
                "compatible_processes": ["extrusion", "moulage", "calandrage"],
                "cost_factor": 0.7
            },
            "UTG": {
                "name": "Verre Ultra-Thin",
                "applications": ["écrans", "optique", "électronique"],
                "properties": {"thickness_um": 50, "transparency": 92},
                "compatible_processes": ["découpe", "traitement chimique"],
                "cost_factor": 3.0
            }
        }
    
    def _load_process_rules(self) -> Dict[str, Any]:
        """Règles de sélection process"""
        return {
            "injection": {
                "tonnages": [100, 250, 500, 1000, 2500, 5000],
                "suitable_for": ["pièces 3D", "haute précision", "grande série"],
                "cycle_time_range": [15, 120],  # secondes
                "energy_factor": 1.2
            },
            "extrusion": {
                "diameters": [45, 90, 120],
                "suitable_for": ["profils", "tubes", "films", "production continue"],
                "speed_range": [1, 50],  # m/min
                "energy_factor": 1.0
            },
            "thermoformage": {
                "machines": ["THF-2000", "THF-3000"],
                "suitable_for": ["coques", "blisters", "pièces minces"],
                "cycle_time_range": [10, 60],
                "energy_factor": 0.8
            },
            "peinture": {
                "robots": ["KUKA-PNT-1", "KUKA-PNT-2"],
                "suitable_for": ["finition", "protection", "esthétique"],
                "atex_required": True,
                "energy_factor": 0.5
            }
        }
    
    async def decide_material_process(
        self, 
        product_specs: Dict[str, Any],
        constraints: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Décision automatique matière + process
        
        Args:
            product_specs: Spécifications produit (application, dimensions, propriétés)
            constraints: Contraintes (coût max, délai, marché export)
        
        Returns:
            Décision avec matière, process, paramètres, justification
        """
        constraints = constraints or {}
        
        # Si LLM disponible, utiliser IA avancée
        if self.llm:
            return await self._decide_with_llm(product_specs, constraints)
        
        # Sinon, règles déterministes
        return self._decide_with_rules(product_specs, constraints)
    
    async def _decide_with_llm(
        self, 
        specs: Dict[str, Any], 
        constraints: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Décision avec LLM (GPT-4o / Claude)"""
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", """Tu es le CERVEAU DIGITAL ALLO MAISON 5.0, expert en sélection matériaux polymères et process industriels.
            
Contexte usine ALLO MAISON:
- Injection: 100T à 5000T
- Extrusion SPC
- Thermoformage
- Peinture robotisée (zone ATEX)
- Recyclage SBR/EPDM
- Verre UTG

Matériaux disponibles: PU, Polyurée, Époxy, PP, PE, SBR recyclé, EPDM recyclé, Verre UTG

Tu dois fournir une décision JSON avec:
- material_code: code matière
- material_justification: pourquoi ce matériau
- process_code: INJ/EXT/THF/PNT
- process_params: paramètres process
- estimated_cost_factor: facteur coût
- estimated_cycle_time: temps cycle estimé
- quality_risks: risques qualité
- alternative_material: alternative si rupture
"""),
            ("human", """Spécifications produit: {specs}
Contraintes: {constraints}

Fournis ta décision en JSON.""")
        ])
        
        try:
            chain = LLMChain(llm=self.llm, prompt=prompt)
            result = await chain.arun(
                specs=json.dumps(specs, ensure_ascii=False),
                constraints=json.dumps(constraints, ensure_ascii=False)
            )
            
            # Parser le JSON
            decision = json.loads(result)
            decision["decision_source"] = "AI_LLM"
            decision["confidence"] = 0.95
            decision["requires_ceo_validation"] = False
            
            return decision
            
        except Exception as e:
            logger.error(f"Erreur LLM: {e}")
            return self._decide_with_rules(specs, constraints)
    
    def _decide_with_rules(
        self, 
        specs: Dict[str, Any], 
        constraints: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Décision par règles déterministes (fallback)"""
        
        application = specs.get("application", "").lower()
        dimensions = specs.get("dimensions", {})
        quantity = specs.get("quantity", 1000)
        
        # Sélection matière par application
        material_code = "PP"  # Défaut
        
        if "isolation" in application or "joint" in application:
            material_code = "PU"
        elif "revêtement" in application or "étanchéité" in application:
            material_code = "POLYUREA"
        elif "composite" in application or "adhésif" in application:
            material_code = "EPOXY"
        elif "film" in application or "tube" in application:
            material_code = "PE"
        elif "sol" in application or "tapis" in application:
            material_code = "SBR"
        elif "auto" in application and "joint" in application:
            material_code = "EPDM"
        elif "écran" in application or "optique" in application:
            material_code = "UTG"
        
        # Respecter contrainte recyclé si demandée
        if constraints.get("recycled_required"):
            if material_code not in ["SBR", "EPDM"]:
                material_code = "SBR"
        
        material_info = self.material_knowledge.get(material_code, {})
        
        # Sélection process
        compatible = material_info.get("compatible_processes", ["injection"])
        
        if quantity > 10000 and "injection" in compatible:
            process_code = "INJ"
            process_params = {"tonnage": self._select_tonnage(dimensions)}
        elif "extrusion" in compatible and self._is_continuous_profile(specs):
            process_code = "EXT"
            process_params = {"diameter": 90, "speed": 10}
        elif "thermoformage" in compatible and self._is_thin_shell(specs):
            process_code = "THF"
            process_params = {"machine": "THF-2000"}
        else:
            process_code = "INJ"
            process_params = {"tonnage": 500}
        
        return {
            "material_code": material_code,
            "material_name": material_info.get("name", material_code),
            "material_justification": f"Sélectionné pour application: {application}",
            "process_code": process_code,
            "process_params": process_params,
            "estimated_cost_factor": material_info.get("cost_factor", 1.0),
            "estimated_cycle_time": 45,
            "quality_risks": [],
            "alternative_material": "PP",
            "decision_source": "RULES",
            "confidence": 0.85,
            "requires_ceo_validation": False,
            "timestamp": datetime.now().isoformat()
        }
    
    def _select_tonnage(self, dimensions: Dict) -> int:
        """Sélectionne le tonnage presse adapté"""
        volume = dimensions.get("volume_cm3", 100)
        
        if volume < 50:
            return 100
        elif volume < 200:
            return 250
        elif volume < 500:
            return 500
        elif volume < 1500:
            return 1000
        elif volume < 5000:
            return 2500
        else:
            return 5000
    
    def _is_continuous_profile(self, specs: Dict) -> bool:
        """Vérifie si le produit est un profil continu"""
        return specs.get("geometry", "") in ["profile", "tube", "film", "sheet"]
    
    def _is_thin_shell(self, specs: Dict) -> bool:
        """Vérifie si le produit est une coque mince"""
        thickness = specs.get("dimensions", {}).get("thickness_mm", 5)
        return thickness < 3 and specs.get("geometry", "") in ["shell", "tray", "blister"]
    
    def validate_decision(
        self, 
        decision: Dict[str, Any], 
        user_role: str = "operator"
    ) -> Tuple[bool, str]:
        """
        Valide une décision
        Seul le CEO valide les décisions stratégiques
        """
        requires_ceo = decision.get("requires_ceo_validation", False)
        
        if requires_ceo and user_role != "CEO":
            return False, "Décision stratégique - Validation CEO requise"
        
        # Vérifications automatiques
        material = decision.get("material_code")
        if material not in self.material_knowledge:
            return False, f"Matériau inconnu: {material}"
        
        return True, "Décision validée automatiquement"


# Singleton
_decision_engine = None

def get_decision_engine() -> DecisionEngine:
    global _decision_engine
    if _decision_engine is None:
        _decision_engine = DecisionEngine()
    return _decision_engine
