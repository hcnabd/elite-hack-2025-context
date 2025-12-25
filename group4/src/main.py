"""
===========================================
GROUPE 4 : Business et Catalogue
Point d'entrée principal
===========================================

Modules:
- Module 7: Business Plan Generator (Excel)
- Module 9: Catalogue Produits Multi-format

Usage:
    # API FastAPI
    python -m src.main

    # Streamlit Preview
    streamlit run src/preview/streamlit_app.py
"""
import sys
from pathlib import Path

# Ajouter le chemin pour les imports
sys.path.insert(0, str(Path(__file__).parent))

import uvicorn
from loguru import logger

from src.config import settings
from src.api import app


def setup_logging():
    """Configure le logging"""
    logger.remove()
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level=settings.log_level
    )
    logger.add(
        settings.output_dir / "logs" / "app_{time}.log",
        rotation="10 MB",
        retention="7 days",
        level="DEBUG"
    )


def main():
    """Point d'entrée principal"""
    setup_logging()
    
    logger.info("=" * 50)
    logger.info("RIBIF Group 4 - Business & Catalogue")
    logger.info(f"Version: {settings.api_version}")
    logger.info("=" * 50)
    logger.info(f"API: http://{settings.api_host}:{settings.api_port}")
    logger.info(f"Docs: http://{settings.api_host}:{settings.api_port}/docs")
    logger.info(f"Output: {settings.output_dir}")
    logger.info("=" * 50)
    
    # Démarrer le serveur
    uvicorn.run(
        "api:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=False,
        log_level=settings.log_level.lower()
    )


if __name__ == "__main__":
    main()
