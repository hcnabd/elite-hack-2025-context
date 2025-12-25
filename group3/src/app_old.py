"""
===========================================
GROUPE 3 : Sourcing et Négociations
Module 4 : Sourcing automatique fournisseurs
Module 5 : Négociation IA (texte et vocal)
===========================================
"""

import os
import json
import asyncio
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime
from enum import Enum

import requests
from bs4 import BeautifulSoup
import pandas as pd
from openai import OpenAI

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential
from cachetools import TTLCache

# ===========================================
# Configuration
# ===========================================
app = FastAPI(
    title="RIBIF - Module Sourcing & Négociations",
    description="Sourcing automatique et négociation IA",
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
CACHE_DIR = Path("/app/cache")

for d in [DATA_DIR, CACHE_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# Client OpenAI
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
openai_client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

# Cache pour les résultats de sourcing
sourcing_cache = TTLCache(maxsize=1000, ttl=3600)  # 1 heure

# ===========================================
# Modèles Pydantic
# ===========================================
class SupplierCategory(str, Enum):
    MACHINERY = "machinery"
    RAW_MATERIALS = "raw_materials"
    COMPONENTS = "components"
    ELECTRONICS = "electronics"
    PACKAGING = "packaging"
    SERVICES = "services"

class SourcingRequest(BaseModel):
    """Requête de sourcing"""
    product_name: str
    category: SupplierCategory
    quantity: int
    specifications: Dict[str, Any] = {}
    target_price: Optional[float] = None
    region: str = "France"
    max_suppliers: int = 10

class Supplier(BaseModel):
    """Informations fournisseur"""
    name: str
    website: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: str
    rating: float = 0.0
    products: List[str] = []
    price_range: Optional[str] = None
    lead_time_days: Optional[int] = None

class SourcingResult(BaseModel):
    """Résultat de sourcing"""
    request_id: str
    product_name: str
    suppliers: List[Supplier]
    searched_at: str
    sources_checked: List[str]

class NegotiationMode(str, Enum):
    TEXT = "text"
    EMAIL = "email"
    VOICE = "voice"

class NegotiationRequest(BaseModel):
    """Requête de négociation"""
    supplier: Supplier
    product_name: str
    target_price: float
    quantity: int
    initial_offer: float
    mode: NegotiationMode = NegotiationMode.TEXT
    max_rounds: int = 5
    min_acceptable_price: float = None

class NegotiationMessage(BaseModel):
    """Message de négociation"""
    role: str  # "buyer" or "supplier"
    content: str
    timestamp: str
    price_mentioned: Optional[float] = None

class NegotiationResult(BaseModel):
    """Résultat de négociation"""
    negotiation_id: str
    supplier_name: str
    product_name: str
    initial_price: float
    final_price: float
    discount_percent: float
    status: str  # "success", "failed", "pending"
    conversation: List[NegotiationMessage]
    completed_at: str

# ===========================================
# Module 4 : Sourcing Automatique
# ===========================================
class SupplierSourcing:
    """Moteur de sourcing fournisseurs"""
    
    # Sources de données simulées (en production: APIs réelles)
    MOCK_SUPPLIERS = {
        SupplierCategory.MACHINERY: [
            Supplier(name="IndustrialTech Pro", location="Lyon", rating=4.5,
                    products=["CNC", "Tours", "Fraiseuses"], website="https://industrialtech.example.com"),
            Supplier(name="MachineWorld", location="Paris", rating=4.2,
                    products=["Robots", "Convoyeurs"], website="https://machineworld.example.com"),
            Supplier(name="Équipements Dupont", location="Marseille", rating=4.8,
                    products=["Presses", "Découpe laser"]),
        ],
        SupplierCategory.RAW_MATERIALS: [
            Supplier(name="AcierPlus", location="Dunkerque", rating=4.6,
                    products=["Acier", "Inox", "Aluminium"]),
            Supplier(name="MatériauxPro", location="Bordeaux", rating=4.3,
                    products=["Plastiques", "Composites"]),
        ],
        SupplierCategory.COMPONENTS: [
            Supplier(name="ComponentsFactory", location="Toulouse", rating=4.4,
                    products=["Roulements", "Engrenages", "Joints"]),
            Supplier(name="TechParts", location="Nantes", rating=4.1,
                    products=["Capteurs", "Actionneurs"]),
        ],
        SupplierCategory.ELECTRONICS: [
            Supplier(name="ElectroPro", location="Grenoble", rating=4.7,
                    products=["Automates", "Variateurs", "IHM"]),
            Supplier(name="ControlSystems", location="Strasbourg", rating=4.5,
                    products=["PLC", "Servomoteurs"]),
        ],
    }
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "RIBIF-Sourcing-Bot/1.0"
        })
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def search_suppliers(self, request: SourcingRequest) -> SourcingResult:
        """Recherche des fournisseurs"""
        logger.info(f"Sourcing: {request.product_name} ({request.category})")
        
        request_id = f"src_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        # Vérifier le cache
        cache_key = f"{request.product_name}_{request.category}_{request.region}"
        if cache_key in sourcing_cache:
            logger.info("Résultat trouvé en cache")
            cached = sourcing_cache[cache_key]
            cached.request_id = request_id
            return cached
        
        suppliers = []
        sources_checked = []
        
        # 1. Recherche dans la base mock
        mock_results = self._search_mock_database(request)
        suppliers.extend(mock_results)
        sources_checked.append("internal_database")
        
        # 2. En production: scraping de marketplaces (simulé ici)
        # web_results = self._scrape_marketplaces(request)
        # suppliers.extend(web_results)
        # sources_checked.append("marketplaces")
        
        # 3. Scoring et tri
        suppliers = self._rank_suppliers(suppliers, request)
        
        # Limiter le nombre de résultats
        suppliers = suppliers[:request.max_suppliers]
        
        result = SourcingResult(
            request_id=request_id,
            product_name=request.product_name,
            suppliers=suppliers,
            searched_at=datetime.now().isoformat(),
            sources_checked=sources_checked
        )
        
        # Mettre en cache
        sourcing_cache[cache_key] = result
        
        # Sauvegarder
        self._save_result(result)
        
        return result
    
    def _search_mock_database(self, request: SourcingRequest) -> List[Supplier]:
        """Recherche dans la base simulée"""
        category_suppliers = self.MOCK_SUPPLIERS.get(request.category, [])
        
        # Filtrer par région si spécifié
        if request.region and request.region != "France":
            category_suppliers = [
                s for s in category_suppliers 
                if request.region.lower() in s.location.lower()
            ]
        
        return category_suppliers
    
    def _scrape_marketplaces(self, request: SourcingRequest) -> List[Supplier]:
        """Scrape les marketplaces (simulé)"""
        # En production: Selenium pour scraper des sites comme
        # - Alibaba, Made-in-China
        # - DirectIndustry, Europages
        # - Kompass
        return []
    
    def _rank_suppliers(self, suppliers: List[Supplier], request: SourcingRequest) -> List[Supplier]:
        """Score et classe les fournisseurs"""
        scored = []
        
        for supplier in suppliers:
            score = supplier.rating * 20  # Base sur le rating
            
            # Bonus si produit exact trouvé
            product_match = any(
                request.product_name.lower() in p.lower() 
                for p in supplier.products
            )
            if product_match:
                score += 20
            
            # Bonus proximité géographique
            if request.region.lower() in supplier.location.lower():
                score += 10
            
            scored.append((score, supplier))
        
        # Trier par score décroissant
        scored.sort(key=lambda x: x[0], reverse=True)
        
        return [s for _, s in scored]
    
    def _save_result(self, result: SourcingResult):
        """Sauvegarde le résultat"""
        filepath = DATA_DIR / f"sourcing_{result.request_id}.json"
        filepath.write_text(result.model_dump_json(indent=2))

# ===========================================
# Module 5 : Négociation IA
# ===========================================
class NegotiationAgent:
    """Agent de négociation IA"""
    
    NEGOTIATION_PROMPT = """Tu es un agent de négociation expert pour une entreprise industrielle.
    
Tu dois négocier le prix d'un produit avec un fournisseur.
Contexte:
- Produit: {product_name}
- Quantité: {quantity} unités
- Prix initial proposé par le fournisseur: {initial_offer}€
- Notre prix cible: {target_price}€
- Prix minimum acceptable: {min_price}€

Règles de négociation:
1. Sois professionnel et courtois
2. Mentionne les volumes importants comme levier
3. Évoque la possibilité d'un partenariat long terme
4. Ne dépasse jamais le budget
5. Propose des compromis (délai de paiement, volumes garantis)

Historique de la conversation:
{conversation_history}

Génère la prochaine réponse de l'acheteur (toi) pour continuer la négociation.
Réponds uniquement avec le message, sans préfixe.
"""
    
    SUPPLIER_SIMULATION_PROMPT = """Tu simules un fournisseur industriel en négociation.
    
Contexte:
- Produit: {product_name}
- Prix initial: {initial_offer}€
- Coût de production estimé: {cost}€
- Marge minimale: 15%

Le client vient de dire: "{last_message}"

Réponds comme le fournisseur. Tu peux:
1. Accepter si le prix est acceptable (> coût + 15%)
2. Contre-proposer avec un prix légèrement réduit
3. Offrir des avantages (délai, garantie) au lieu de baisser le prix
4. Refuser poliment si le prix est trop bas

Réponds uniquement avec le message du fournisseur, sans préfixe.
Si tu acceptes une offre finale, termine par [DEAL ACCEPTÉ].
"""
    
    def __init__(self):
        self.client = openai_client
    
    async def negotiate(self, request: NegotiationRequest) -> NegotiationResult:
        """Lance une négociation automatique"""
        logger.info(f"Négociation avec {request.supplier.name} pour {request.product_name}")
        
        negotiation_id = f"neg_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        conversation: List[NegotiationMessage] = []
        current_price = request.initial_offer
        min_price = request.min_acceptable_price or request.target_price * 0.9
        
        # Message d'ouverture
        opening = self._create_opening_message(request)
        conversation.append(NegotiationMessage(
            role="buyer",
            content=opening,
            timestamp=datetime.now().isoformat(),
            price_mentioned=request.target_price
        ))
        
        status = "pending"
        final_price = request.initial_offer
        
        # Boucle de négociation
        for round_num in range(request.max_rounds):
            # Simuler la réponse du fournisseur
            supplier_response = await self._simulate_supplier_response(
                request, conversation, current_price
            )
            
            conversation.append(NegotiationMessage(
                role="supplier",
                content=supplier_response["message"],
                timestamp=datetime.now().isoformat(),
                price_mentioned=supplier_response.get("price")
            ))
            
            # Vérifier si deal accepté
            if "[DEAL ACCEPTÉ]" in supplier_response["message"]:
                status = "success"
                final_price = supplier_response.get("price", current_price)
                break
            
            # Générer la réponse de l'acheteur
            if self.client:
                buyer_response = await self._generate_buyer_response(request, conversation)
            else:
                buyer_response = self._mock_buyer_response(request, round_num)
            
            conversation.append(NegotiationMessage(
                role="buyer",
                content=buyer_response["message"],
                timestamp=datetime.now().isoformat(),
                price_mentioned=buyer_response.get("price")
            ))
            
            if buyer_response.get("price"):
                current_price = buyer_response["price"]
        
        if status == "pending":
            status = "failed"
        
        discount = ((request.initial_offer - final_price) / request.initial_offer) * 100
        
        result = NegotiationResult(
            negotiation_id=negotiation_id,
            supplier_name=request.supplier.name,
            product_name=request.product_name,
            initial_price=request.initial_offer,
            final_price=final_price,
            discount_percent=round(discount, 2),
            status=status,
            conversation=conversation,
            completed_at=datetime.now().isoformat()
        )
        
        # Sauvegarder
        self._save_negotiation(result)
        
        return result
    
    def _create_opening_message(self, request: NegotiationRequest) -> str:
        """Crée le message d'ouverture"""
        return f"""Bonjour,

Nous sommes intéressés par l'achat de {request.quantity} unités de {request.product_name}.

Nous avons noté votre prix de {request.initial_offer}€/unité. Compte tenu de notre volume de commande et de notre intention d'établir un partenariat à long terme, nous souhaiterions discuter d'un tarif préférentiel.

Pourriez-vous nous proposer un prix pour cette quantité ?

Cordialement,
Service Achats RIBIF"""
    
    async def _generate_buyer_response(self, request: NegotiationRequest, 
                                        conversation: List[NegotiationMessage]) -> Dict[str, Any]:
        """Génère une réponse via GPT"""
        conv_history = "\n".join([
            f"{'Acheteur' if m.role == 'buyer' else 'Fournisseur'}: {m.content}"
            for m in conversation
        ])
        
        prompt = self.NEGOTIATION_PROMPT.format(
            product_name=request.product_name,
            quantity=request.quantity,
            initial_offer=request.initial_offer,
            target_price=request.target_price,
            min_price=request.min_acceptable_price or request.target_price * 0.9,
            conversation_history=conv_history
        )
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=300
            )
            
            message = response.choices[0].message.content
            
            # Extraire le prix mentionné
            import re
            prices = re.findall(r'(\d+(?:[.,]\d+)?)\s*€', message)
            price = float(prices[-1].replace(',', '.')) if prices else None
            
            return {"message": message, "price": price}
            
        except Exception as e:
            logger.error(f"Erreur GPT: {e}")
            return self._mock_buyer_response(request, len(conversation))
    
    async def _simulate_supplier_response(self, request: NegotiationRequest,
                                          conversation: List[NegotiationMessage],
                                          current_offer: float) -> Dict[str, Any]:
        """Simule la réponse du fournisseur"""
        last_buyer_msg = conversation[-1].content if conversation else ""
        
        # Simulation simple sans API
        cost = request.initial_offer * 0.7  # Estimation coût
        min_acceptable = cost * 1.15
        
        # Extraire le dernier prix proposé par l'acheteur
        import re
        prices = re.findall(r'(\d+(?:[.,]\d+)?)\s*€', last_buyer_msg)
        buyer_offer = float(prices[-1].replace(',', '.')) if prices else current_offer
        
        if buyer_offer >= min_acceptable:
            # Accepter avec une petite remise
            final = buyer_offer * 0.98
            return {
                "message": f"Après discussion interne, nous acceptons votre proposition. "
                          f"Nous pouvons vous offrir ce produit à {final:.2f}€/unité pour "
                          f"{request.quantity} unités. [DEAL ACCEPTÉ]",
                "price": final
            }
        elif buyer_offer >= min_acceptable * 0.95:
            # Contre-proposition proche
            counter = (buyer_offer + request.initial_offer) / 2
            return {
                "message": f"Nous comprenons votre position. Notre meilleure offre serait "
                          f"{counter:.2f}€/unité, incluant une garantie étendue de 2 ans.",
                "price": counter
            }
        else:
            # Refus poli avec contre-proposition
            counter = request.initial_offer * 0.92
            return {
                "message": f"Malheureusement, nous ne pouvons pas descendre aussi bas. "
                          f"Le mieux que nous puissions faire est {counter:.2f}€/unité, "
                          f"avec livraison gratuite.",
                "price": counter
            }
    
    def _mock_buyer_response(self, request: NegotiationRequest, round_num: int) -> Dict[str, Any]:
        """Réponse mock sans API"""
        base = request.initial_offer
        target = request.target_price
        
        # Progression vers le prix cible
        progress = min(0.8, (round_num + 1) * 0.2)
        offer = base - (base - target) * progress
        
        return {
            "message": f"Nous apprécions votre flexibilité. Nous pourrions accepter "
                      f"{offer:.2f}€/unité si vous pouvez également garantir un délai "
                      f"de livraison de 2 semaines.",
            "price": offer
        }
    
    def _save_negotiation(self, result: NegotiationResult):
        """Sauvegarde la négociation"""
        filepath = DATA_DIR / f"negotiation_{result.negotiation_id}.json"
        filepath.write_text(result.model_dump_json(indent=2))

# ===========================================
# Instances globales
# ===========================================
sourcing_engine = SupplierSourcing()
negotiation_agent = NegotiationAgent()

# ===========================================
# Routes API
# ===========================================
@app.get("/")
async def root():
    """Route racine"""
    return {
        "service": "RIBIF Group 3 - Sourcing & Négociations",
        "modules": ["Module 4: Sourcing", "Module 5: Négociation IA"],
        "status": "running",
        "version": "1.0.0",
        "openai_configured": openai_client is not None
    }

@app.get("/health")
async def health_check():
    """Healthcheck endpoint"""
    return {
        "status": "healthy",
        "openai_available": openai_client is not None,
        "cache_size": len(sourcing_cache)
    }

@app.post("/sourcing/search", response_model=SourcingResult)
async def search_suppliers(request: SourcingRequest):
    """Recherche des fournisseurs"""
    try:
        result = sourcing_engine.search_suppliers(request)
        return result
    except Exception as e:
        logger.error(f"Erreur sourcing: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/sourcing/categories")
async def list_categories():
    """Liste les catégories de fournisseurs"""
    return {
        "categories": [c.value for c in SupplierCategory],
        "descriptions": {
            "machinery": "Machines industrielles (CNC, robots, etc.)",
            "raw_materials": "Matières premières (métaux, plastiques, etc.)",
            "components": "Composants mécaniques",
            "electronics": "Électronique industrielle",
            "packaging": "Emballage et conditionnement",
            "services": "Services industriels"
        }
    }

@app.post("/negotiation/start", response_model=NegotiationResult)
async def start_negotiation(request: NegotiationRequest):
    """Lance une négociation automatique"""
    try:
        result = await negotiation_agent.negotiate(request)
        return result
    except Exception as e:
        logger.error(f"Erreur négociation: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/negotiation/message")
async def send_negotiation_message(
    negotiation_id: str,
    message: str
):
    """Envoie un message dans une négociation en cours"""
    # Pour les négociations interactives (non auto)
    return {
        "status": "received",
        "negotiation_id": negotiation_id,
        "message_length": len(message)
    }

@app.get("/data/sourcing")
async def list_sourcing_results():
    """Liste les résultats de sourcing"""
    files = list(DATA_DIR.glob("sourcing_*.json"))
    return {
        "count": len(files),
        "files": [f.name for f in files[-10:]]  # 10 derniers
    }

@app.get("/data/negotiations")
async def list_negotiations():
    """Liste les négociations"""
    files = list(DATA_DIR.glob("negotiation_*.json"))
    return {
        "count": len(files),
        "files": [f.name for f in files[-10:]]
    }

# ===========================================
# Point d'entrée
# ===========================================
if __name__ == "__main__":
    import uvicorn
    
    logger.info("Démarrage du service Group 3 - Sourcing & Négociations")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
