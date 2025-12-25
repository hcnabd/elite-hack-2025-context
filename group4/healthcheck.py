#!/usr/bin/env python3
"""
Healthcheck script pour Group 4 - Business et Catalogue v2.0
"""
import sys
import os

def check_health():
    """Vérifie l'état du service"""
    try:
        # Vérifier les imports critiques
        print("Checking imports...")
        import pandas
        import openpyxl
        import jinja2
        import matplotlib
        import fastapi
        
        # Vérifier ReportLab (PDF fallback)
        try:
            import reportlab
            print("✓ ReportLab disponible")
        except ImportError:
            print("⚠ ReportLab non disponible")
        
        # Vérifier Streamlit
        try:
            import streamlit
            print("✓ Streamlit disponible")
        except ImportError:
            print("⚠ Streamlit non disponible")
        
        # Vérifier Pandoc
        import subprocess
        result = subprocess.run(['pandoc', '--version'], capture_output=True, timeout=5)
        if result.returncode == 0:
            print("✓ Pandoc disponible")
        else:
            print("⚠ Pandoc non disponible")
        
        # Vérifier l'accès aux répertoires
        from pathlib import Path
        app_home = Path(os.environ.get('APP_HOME', '/app'))
        
        for dir_name in ["data", "output", "templates", "output/logs"]:
            dir_path = app_home / dir_name
            if not dir_path.exists():
                dir_path.mkdir(parents=True, exist_ok=True)
            print(f"✓ Répertoire {dir_name} accessible")
        
        # Vérifier l'API (si en cours d'exécution)
        try:
            import httpx
            response = httpx.get("http://localhost:8003/health", timeout=5)
            if response.status_code == 200:
                print("✓ API en cours d'exécution")
            else:
                print("⚠ API non accessible")
        except Exception:
            print("⚠ API non démarrée (normal au démarrage)")
        
        print("\n✅ Health check passed")
        return 0
        
    except Exception as e:
        print(f"\n❌ Health check failed: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(check_health())
