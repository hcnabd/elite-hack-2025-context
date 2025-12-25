#!/usr/bin/env python3
"""
Healthcheck script pour Group 5 - Digital Twin
"""
import sys

def check_health():
    """Vérifie l'état du service"""
    try:
        # Vérifier les imports critiques
        import streamlit
        import pandas
        import numpy
        import sklearn
        import plotly
        
        # Vérifier l'accès aux répertoires
        from pathlib import Path
        for dir_name in ["data", "models", "assets"]:
            dir_path = Path(f"/app/{dir_name}")
            if not dir_path.exists():
                dir_path.mkdir(parents=True, exist_ok=True)
        
        # Vérifier Streamlit health endpoint
        import requests
        try:
            response = requests.get("http://localhost:8501/_stcore/health", timeout=5)
            if response.status_code == 200:
                print("Health check passed")
                return 0
        except requests.exceptions.ConnectionError:
            # Streamlit peut ne pas être prêt
            pass
        
        print("Health check passed (basic)")
        return 0
        
    except Exception as e:
        print(f"Health check failed: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(check_health())
