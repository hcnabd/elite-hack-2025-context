#!/usr/bin/env python3
"""
Healthcheck script pour Group 1 - Import et Analyse
Vérifie que le service est opérationnel
"""
import sys

def check_health():
    """Vérifie l'état du service"""
    try:
        # Vérifier les imports critiques
        import pandas
        import fastapi
        
        # SpaCy est optionnel
        try:
            import spacy
            spacy.load("fr_core_news_sm")
            print("SpaCy: fr_core_news_sm loaded")
        except Exception:
            try:
                spacy.load("en_core_web_sm")
                print("SpaCy: en_core_web_sm loaded (fallback)")
            except Exception:
                print("SpaCy: No model available (optional)")
        
        # Vérifier l'accès au répertoire data
        from pathlib import Path
        data_dir = Path("/app/data")
        if not data_dir.exists():
            data_dir.mkdir(parents=True, exist_ok=True)
        
        print("Health check passed")
        return 0
        
    except Exception as e:
        print(f"Health check failed: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(check_health())
