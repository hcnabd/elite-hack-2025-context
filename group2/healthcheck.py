#!/usr/bin/env python3
"""
Healthcheck script pour Group 2 - Modélisation et Visualisation
"""
import sys

def check_health():
    """Vérifie l'état du service"""
    try:
        # Vérifier les imports critiques
        import ezdxf
        import cv2
        import numpy as np
        from PIL import Image
        
        # Vérifier FFmpeg
        import subprocess
        result = subprocess.run(['ffmpeg', '-version'], capture_output=True, timeout=5)
        if result.returncode != 0:
            raise Exception("FFmpeg non disponible")
        
        # Vérifier l'accès aux répertoires
        from pathlib import Path
        for dir_name in ["data", "output", "templates"]:
            dir_path = Path(f"/app/{dir_name}")
            if not dir_path.exists():
                dir_path.mkdir(parents=True, exist_ok=True)
        
        print("Health check passed")
        return 0
        
    except Exception as e:
        print(f"Health check failed: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(check_health())
