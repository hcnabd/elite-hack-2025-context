"""
===========================================
GROUPE 1 : Import et Analyse de Base
Module 1 : Extraction automatique des spécifications
Module 6 : Calcul TCO (Total Cost of Ownership)
===========================================
"""

import os
import json
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime

import fitz  # PyMuPDF
import pandas as pd
import spacy
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from loguru import logger

# ===========================================
# Configuration
# ===========================================
app = FastAPI(
    title="RIBIF - Module Import & Analyse",
    description="Extraction automatique des specs et calcul TCO",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Charger le modèle NLP
nlp = None
try:
    nlp = spacy.load("fr_core_news_sm")
    logger.info("Modèle spaCy français chargé avec succès")
except Exception:
    try:
        nlp = spacy.load("en_core_web_sm")
        logger.info("Modèle spaCy anglais chargé (fallback)")
    except Exception as e:
        logger.warning(f"Aucun modèle spaCy disponible: {e}. NLP désactivé.")
        nlp = None

DATA_DIR = Path("/app/data")
DATA_DIR.mkdir(parents=True, exist_ok=True)

# ===========================================
# Modèles Pydantic
# ===========================================
class SpecificationExtract(BaseModel):
    """Spécifications extraites d'un document"""
    filename: str
    extracted_at: str
    dimensions: Dict[str, Any] = {}
    materials: List[str] = []
    quantities: Dict[str, float] = {}
    technical_specs: Dict[str, Any] = {}
    raw_text: Optional[str] = None

class TCORequest(BaseModel):
    """Requête de calcul TCO"""
    project_name: str
    equipment_cost: float
    installation_cost: float
    annual_maintenance: float
    energy_cost_per_year: float
    lifespan_years: int = 10
    discount_rate: float = 0.05

class TCOResult(BaseModel):
    """Résultat du calcul TCO"""
    project_name: str
    total_tco: float
    annual_tco: float
    breakdown: Dict[str, float]
    npv: float
    calculated_at: str

# ===========================================
# Module 1 : Extraction des Spécifications
# ===========================================
class SpecificationExtractor:
    """Extracteur de spécifications depuis PDF/documents"""
    
    DIMENSION_PATTERNS = [
        r'(\d+(?:[.,]\d+)?)\s*(mm|cm|m|pouces?|")',
        r'L\s*[x×]\s*l\s*[x×]\s*H\s*:\s*(\d+(?:[.,]\d+)?)',
    ]
    
    MATERIAL_KEYWORDS = [
        "acier", "aluminium", "inox", "plastique", "pvc", 
        "bois", "verre", "béton", "cuivre", "laiton",
        "composite", "carbone", "titane"
    ]
    
    def __init__(self):
        self.nlp = nlp
    
    def extract_from_pdf(self, pdf_path: Path) -> SpecificationExtract:
        """Extrait les spécifications d'un fichier PDF"""
        logger.info(f"Extraction depuis: {pdf_path}")
        
        text_content = []
        dimensions = {}
        materials = []
        quantities = {}
        technical_specs = {}
        
        try:
            doc = fitz.open(pdf_path)
            
            for page_num, page in enumerate(doc):
                text = page.get_text()
                text_content.append(text)
                
                # Extraire les matériaux
                text_lower = text.lower()
                for material in self.MATERIAL_KEYWORDS:
                    if material in text_lower and material not in materials:
                        materials.append(material)
                
                # Extraire les dimensions (regex simplifié)
                import re
                dim_matches = re.findall(r'(\d+(?:[.,]\d+)?)\s*(mm|cm|m)', text)
                for value, unit in dim_matches:
                    key = f"dim_{len(dimensions)}"
                    dimensions[key] = {"value": float(value.replace(',', '.')), "unit": unit}
                
                # Extraire les quantités
                qty_matches = re.findall(r'[Qq]uantit[ée]\s*:\s*(\d+)', text)
                for i, qty in enumerate(qty_matches):
                    quantities[f"qty_{i}"] = float(qty)
            
            doc.close()
            
            # Analyse NLP si disponible
            if self.nlp and text_content:
                full_text = "\n".join(text_content[:3])  # Limiter pour performance
                doc_nlp = self.nlp(full_text[:10000])  # Limiter la taille
                
                # Extraire les entités nommées
                for ent in doc_nlp.ents:
                    if ent.label_ in ["ORG", "PRODUCT"]:
                        technical_specs[ent.label_] = technical_specs.get(ent.label_, [])
                        if ent.text not in technical_specs[ent.label_]:
                            technical_specs[ent.label_].append(ent.text)
            
        except Exception as e:
            logger.error(f"Erreur extraction PDF: {e}")
            raise HTTPException(status_code=500, detail=f"Erreur extraction: {str(e)}")
        
        return SpecificationExtract(
            filename=pdf_path.name,
            extracted_at=datetime.now().isoformat(),
            dimensions=dimensions,
            materials=materials,
            quantities=quantities,
            technical_specs=technical_specs,
            raw_text="\n".join(text_content)[:5000] if text_content else None
        )
    
    def classify_document(self, text: str) -> Dict[str, float]:
        """Classifie le type de document"""
        categories = {
            "cahier_des_charges": ["spécification", "exigence", "fonctionnel", "technique"],
            "devis": ["prix", "coût", "montant", "total", "€", "euro"],
            "plan_technique": ["dimension", "cote", "échelle", "vue", "coupe"],
            "fiche_produit": ["référence", "modèle", "caractéristique", "performance"]
        }
        
        scores = {}
        text_lower = text.lower()
        
        for category, keywords in categories.items():
            score = sum(1 for kw in keywords if kw in text_lower)
            scores[category] = score / len(keywords)
        
        return scores

# ===========================================
# Module 6 : Calcul TCO
# ===========================================
class TCOCalculator:
    """Calculateur de Total Cost of Ownership"""
    
    def calculate(self, request: TCORequest) -> TCOResult:
        """Calcule le TCO complet"""
        logger.info(f"Calcul TCO pour: {request.project_name}")
        
        # Coûts initiaux
        initial_cost = request.equipment_cost + request.installation_cost
        
        # Coûts récurrents annuels
        annual_operating = request.annual_maintenance + request.energy_cost_per_year
        
        # TCO simple (sans actualisation)
        total_operating = annual_operating * request.lifespan_years
        total_tco = initial_cost + total_operating
        
        # NPV (Net Present Value) des coûts
        npv = initial_cost
        for year in range(1, request.lifespan_years + 1):
            npv += annual_operating / ((1 + request.discount_rate) ** year)
        
        # Breakdown détaillé
        breakdown = {
            "equipment": request.equipment_cost,
            "installation": request.installation_cost,
            "maintenance_total": request.annual_maintenance * request.lifespan_years,
            "energy_total": request.energy_cost_per_year * request.lifespan_years,
            "initial_cost": initial_cost,
            "operating_cost": total_operating
        }
        
        return TCOResult(
            project_name=request.project_name,
            total_tco=round(total_tco, 2),
            annual_tco=round(total_tco / request.lifespan_years, 2),
            breakdown=breakdown,
            npv=round(npv, 2),
            calculated_at=datetime.now().isoformat()
        )
    
    def compare_options(self, options: List[TCORequest]) -> pd.DataFrame:
        """Compare plusieurs options TCO"""
        results = []
        for opt in options:
            result = self.calculate(opt)
            results.append({
                "project": result.project_name,
                "total_tco": result.total_tco,
                "annual_tco": result.annual_tco,
                "npv": result.npv
            })
        
        df = pd.DataFrame(results)
        df = df.sort_values("npv")
        df["rank"] = range(1, len(df) + 1)
        
        return df

# ===========================================
# Instances globales
# ===========================================
extractor = SpecificationExtractor()
tco_calculator = TCOCalculator()

# ===========================================
# Routes API
# ===========================================
@app.get("/")
async def root():
    """Route racine"""
    return {
        "service": "RIBIF Group 1 - Import & Analyse",
        "modules": ["Module 1: Extraction Specs", "Module 6: TCO Calculator"],
        "status": "running",
        "version": "1.0.0"
    }

@app.get("/health")
async def health_check():
    """Healthcheck endpoint"""
    return {
        "status": "healthy",
        "nlp_loaded": nlp is not None,
        "data_dir_exists": DATA_DIR.exists()
    }

@app.post("/extract/pdf", response_model=SpecificationExtract)
async def extract_pdf_specs(file: UploadFile = File(...)):
    """Extrait les spécifications d'un fichier PDF"""
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Seuls les fichiers PDF sont acceptés")
    
    # Sauvegarder temporairement
    temp_path = DATA_DIR / f"temp_{file.filename}"
    try:
        content = await file.read()
        temp_path.write_bytes(content)
        
        # Extraire
        result = extractor.extract_from_pdf(temp_path)
        
        # Sauvegarder le résultat
        result_path = DATA_DIR / f"extract_{file.filename}.json"
        result_path.write_text(result.model_dump_json(indent=2))
        
        return result
        
    finally:
        if temp_path.exists():
            temp_path.unlink()

@app.post("/extract/text")
async def extract_text_specs(text: str):
    """Analyse et classifie un texte"""
    classification = extractor.classify_document(text)
    
    materials = []
    for material in extractor.MATERIAL_KEYWORDS:
        if material in text.lower():
            materials.append(material)
    
    return {
        "classification": classification,
        "detected_materials": materials,
        "text_length": len(text)
    }

@app.post("/tco/calculate", response_model=TCOResult)
async def calculate_tco(request: TCORequest):
    """Calcule le TCO pour un projet"""
    result = tco_calculator.calculate(request)
    
    # Sauvegarder
    result_path = DATA_DIR / f"tco_{request.project_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    result_path.write_text(result.model_dump_json(indent=2))
    
    return result

@app.post("/tco/compare")
async def compare_tco(options: List[TCORequest]):
    """Compare plusieurs options TCO"""
    if len(options) < 2:
        raise HTTPException(status_code=400, detail="Au moins 2 options requises")
    
    df = tco_calculator.compare_options(options)
    
    return {
        "comparison": df.to_dict(orient="records"),
        "best_option": df.iloc[0]["project"]
    }

@app.get("/data/list")
async def list_data_files():
    """Liste les fichiers dans le répertoire data"""
    files = []
    for f in DATA_DIR.iterdir():
        if f.is_file():
            files.append({
                "name": f.name,
                "size": f.stat().st_size,
                "modified": datetime.fromtimestamp(f.stat().st_mtime).isoformat()
            })
    return {"files": files}

# ===========================================
# Point d'entrée
# ===========================================
if __name__ == "__main__":
    import uvicorn
    
    logger.info("Démarrage du service Group 1 - Import & Analyse")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8001,
        log_level="info"
    )
