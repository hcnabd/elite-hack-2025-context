"""
Point d'entrée principal - Module 2
Modélisation BIM & Visualisation
ALLO MAISON DIGITAL 5.0

Ce fichier redirige vers l'API modulaire dans api/main.py
L'ancien fichier modeler.py est conservé pour compatibilité.
"""
import sys
from pathlib import Path

# Ajouter src au path
sys.path.insert(0, str(Path(__file__).parent))

# Import de l'application FastAPI modulaire
from api.main import app

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8002,
        reload=True,
        log_level="info"
    )
