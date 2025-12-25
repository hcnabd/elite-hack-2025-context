"""
API FastAPI - Endpoints pour Business Plan et Catalogue
"""
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, HTTPException, BackgroundTasks, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from loguru import logger

from src.config import settings
from src.models import (
    BusinessPlanRequest,
    CatalogRequest,
    GenerationResult,
    AIForecastRequest,
    CatalogFormat,
    ProductEntry,
    ErrorResponse
)
from src.business import BusinessPlanGenerator
from src.catalog import CatalogGenerator
from src.forecasting import AIForecaster
from src.pdf import PDFFactory


def create_app() -> FastAPI:
    """Crée l'application FastAPI"""
    
    app = FastAPI(
        title=settings.api_title,
        description="""
        ## RIBIF Group 4 - Business & Catalogue API
        
        ### Modules disponibles:
        - **Module 7**: Génération Business Plan Excel avec projections financières
        - **Module 9**: Catalogue Produits Multi-format (HTML, PDF, Excel, JSON, Web)
        
        ### Fonctionnalités:
        - Prévisions AI (CapEx/OpEx) compatibles ANDI/AAPI
        - PDF dynamiques via CraftMyPDF ou ReportLab
        - Export web interactif avec Jinja2
        - Prévisualisation Streamlit
        """,
        version=settings.api_version,
        docs_url="/docs",
        redoc_url="/redoc"
    )
    
    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Instances des générateurs
    bp_generator = BusinessPlanGenerator()
    catalog_generator = CatalogGenerator()
    ai_forecaster = AIForecaster()
    pdf_factory = PDFFactory()
    
    # ===========================================
    # Routes générales
    # ===========================================
    
    @app.get("/", tags=["General"])
    async def root():
        """Route racine - Informations du service"""
        return {
            "service": "RIBIF Group 4 - Business & Catalogue",
            "version": settings.api_version,
            "modules": [
                "Module 7: Business Plan Generator",
                "Module 9: Catalogue Multi-format"
            ],
            "features": {
                "ai_forecasting": settings.ai_forecasting_enabled,
                "pdf_engines": pdf_factory.get_available_engines(),
                "streamlit_preview": settings.streamlit_enabled
            },
            "status": "running",
            "timestamp": datetime.now().isoformat()
        }
    
    @app.get("/health", tags=["General"])
    async def health_check():
        """Healthcheck endpoint"""
        return {
            "status": "healthy",
            "components": {
                "output_dir": settings.output_dir.exists(),
                "templates_dir": settings.templates_dir.exists(),
                "pdf_engines": pdf_factory.get_available_engines(),
                "ai_enabled": ai_forecaster.ai_enabled
            },
            "timestamp": datetime.now().isoformat()
        }
    
    @app.get("/config", tags=["General"])
    async def get_config():
        """Configuration actuelle"""
        return {
            "pdf_engine": settings.pdf_engine,
            "ai_forecasting_enabled": settings.ai_forecasting_enabled,
            "craftmypdf_configured": settings.craftmypdf_api_key is not None,
            "available_pdf_engines": pdf_factory.get_available_engines(),
            "output_dir": str(settings.output_dir)
        }
    
    # ===========================================
    # Module 7: Business Plan
    # ===========================================
    
    @app.post(
        "/business-plan/generate",
        response_model=GenerationResult,
        tags=["Business Plan"],
        summary="Générer un Business Plan Excel"
    )
    async def generate_business_plan(request: BusinessPlanRequest):
        """
        Génère un Business Plan Excel complet avec:
        - Résumé exécutif
        - Investissements détaillés
        - Projections financières sur 5 ans
        - Analyse ROI (VAN, TRI, Payback)
        - Graphiques
        - Analyse de sensibilité
        """
        try:
            filepath, result = bp_generator.generate(request)
            
            return GenerationResult(
                filename=filepath.name,
                filepath=str(filepath),
                format="xlsx",
                size_bytes=filepath.stat().st_size,
                created_at=datetime.now().isoformat(),
                metadata={
                    "project_name": request.project_name,
                    "total_investment": sum(request.investments.values()),
                    "projection_years": len(request.revenue_projections),
                    "npv": result.npv,
                    "irr": result.irr,
                    "payback": result.payback_period,
                    "recommendation": result.recommendation
                },
                download_url=f"/download/{filepath.name}"
            )
        except Exception as e:
            logger.error(f"Erreur génération BP: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    @app.post(
        "/business-plan/forecast",
        tags=["Business Plan"],
        summary="Générer des prévisions AI"
    )
    async def generate_forecast(
        request: AIForecastRequest,
        base_revenue: float = Query(100000, description="Revenu de base")
    ):
        """
        Génère des prévisions financières assistées par AI.
        
        Méthodes disponibles:
        - LINEAR: Régression linéaire
        - EXPONENTIAL: Croissance exponentielle
        - MONTE_CARLO: Simulation Monte Carlo
        - AI_ASSISTED: Prévisions optimisées par AI
        """
        try:
            from ..models import ForecastMethod
            result = ai_forecaster.forecast_revenue(
                request,
                base_revenue,
                ForecastMethod.MONTE_CARLO  # Default
            )
            
            return {
                "projections": result.values,
                "confidence_lower": result.confidence_lower,
                "confidence_upper": result.confidence_upper,
                "method": result.method,
                "confidence_score": result.confidence_score,
                "insights": result.insights
            }
        except Exception as e:
            logger.error(f"Erreur forecast: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    @app.post(
        "/business-plan/andi-aapi",
        tags=["Business Plan"],
        summary="Générer projections format ANDI/AAPI"
    )
    async def generate_andi_aapi(request: BusinessPlanRequest):
        """
        Génère les projections au format ANDI/AAPI (Algérie)
        pour les dossiers d'investissement.
        """
        try:
            result = ai_forecaster.generate_andi_aapi_projections(request)
            return result
        except Exception as e:
            logger.error(f"Erreur ANDI/AAPI: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    # ===========================================
    # Module 9: Catalogue
    # ===========================================
    
    @app.post(
        "/catalog/generate",
        response_model=GenerationResult,
        tags=["Catalogue"],
        summary="Générer un catalogue produits"
    )
    async def generate_catalog(request: CatalogRequest):
        """
        Génère un catalogue produits dans le format demandé.
        
        Formats supportés:
        - HTML: Page web stylisée
        - PDF: Document PDF (via ReportLab, WeasyPrint ou CraftMyPDF)
        - EXCEL: Fichier Excel avec plusieurs feuilles
        - JSON: Export JSON structuré
        - WEB: Export web interactif avec recherche
        """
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
                    "include_prices": request.include_prices,
                    "categories": list(set(p.category for p in request.products))
                },
                download_url=f"/download/{filepath.name}"
            )
        except Exception as e:
            logger.error(f"Erreur génération catalogue: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    @app.get(
        "/catalog/formats",
        tags=["Catalogue"],
        summary="Lister les formats disponibles"
    )
    async def list_catalog_formats():
        """Liste les formats de catalogue disponibles"""
        return {
            "formats": [
                {"id": "html", "name": "HTML", "description": "Page web stylisée"},
                {"id": "pdf", "name": "PDF", "description": "Document PDF", "engines": pdf_factory.get_available_engines()},
                {"id": "excel", "name": "Excel", "description": "Fichier Excel avec feuilles multiples"},
                {"id": "json", "name": "JSON", "description": "Export JSON structuré"},
                {"id": "web", "name": "Web", "description": "Export web interactif"}
            ]
        }
    
    @app.post(
        "/catalog/preview",
        tags=["Catalogue"],
        summary="Prévisualiser un catalogue HTML"
    )
    async def preview_catalog(request: CatalogRequest):
        """Génère une prévisualisation HTML du catalogue"""
        from src.catalog.generator import CatalogTemplateEngine
        engine = CatalogTemplateEngine()
        html = engine.render_html(request)
        return {"html": html}
    
    # ===========================================
    # Fichiers
    # ===========================================
    
    @app.get(
        "/download/{filename}",
        tags=["Files"],
        summary="Télécharger un fichier"
    )
    async def download_file(filename: str):
        """Télécharge un fichier généré"""
        filepath = settings.output_dir / filename
        
        if not filepath.exists():
            raise HTTPException(status_code=404, detail="Fichier non trouvé")
        
        # Déterminer le content-type
        content_types = {
            '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            '.pdf': 'application/pdf',
            '.html': 'text/html',
            '.json': 'application/json'
        }
        media_type = content_types.get(filepath.suffix, 'application/octet-stream')
        
        return FileResponse(
            filepath,
            filename=filename,
            media_type=media_type
        )
    
    @app.get(
        "/files/list",
        tags=["Files"],
        summary="Lister les fichiers générés"
    )
    async def list_files(
        format: Optional[str] = Query(None, description="Filtrer par format")
    ):
        """Liste les fichiers générés"""
        files = []
        for f in settings.output_dir.iterdir():
            if f.is_file():
                if format and not f.suffix.lower().endswith(format.lower()):
                    continue
                files.append({
                    "name": f.name,
                    "size": f.stat().st_size,
                    "format": f.suffix[1:] if f.suffix else "unknown",
                    "modified": datetime.fromtimestamp(f.stat().st_mtime).isoformat(),
                    "download_url": f"/download/{f.name}"
                })
        
        files.sort(key=lambda x: x['modified'], reverse=True)
        return {"files": files, "count": len(files)}
    
    @app.delete(
        "/files/{filename}",
        tags=["Files"],
        summary="Supprimer un fichier"
    )
    async def delete_file(filename: str):
        """Supprime un fichier généré"""
        filepath = settings.output_dir / filename
        
        if not filepath.exists():
            raise HTTPException(status_code=404, detail="Fichier non trouvé")
        
        filepath.unlink()
        return {"message": f"Fichier {filename} supprimé"}
    
    return app


# Application FastAPI
app = create_app()
