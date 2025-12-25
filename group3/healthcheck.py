#!/usr/bin/env python3
"""
Healthcheck script pour Group 3 - Sourcing et Négociations
"""
import sys

def check_health():
    """Vérifie l'état du service"""
    try:
        # Vérifier les imports critiques
        import requests
        import openai
        from bs4 import BeautifulSoup
        
        # Test HTTP simple
        response = requests.get("http://localhost:8000/health", timeout=5)
        if response.status_code != 200:
            raise Exception(f"Health endpoint returned {response.status_code}")
        
        print("Health check passed")
        return 0
        
    except requests.exceptions.ConnectionError:
        # Le serveur n'est peut-être pas encore démarré
        print("Server not ready yet")
        return 1
    except Exception as e:
        print(f"Health check failed: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(check_health())
