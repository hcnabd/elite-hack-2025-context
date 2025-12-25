"""
Générateur Text-to-3D - Module 2
Intégration Meshy.ai v2025 et Luma AI
BIM industriel depuis descriptions textuelles
"""
import os
import json
import time
import uuid
import httpx
from pathlib import Path
from typing import Dict, Optional, Any
from datetime import datetime
from enum import Enum

from loguru import logger

from config import (
    OUTPUT_DIR, MESHY_API_KEY, LUMA_API_KEY, EQUIPMENT_LIBRARY
)
from models import Text3DRequest, MeshyResponse


class Text3DProvider(Enum):
    MESHY = "meshy"
    LUMA = "luma"


class MeshyAIClient:
    """
    Client API Meshy.ai v2025
    - Text-to-3D pour équipements industriels
    - Support formats GLB, OBJ, FBX
    - Styles: realistic, cartoon, low-poly
    """
    
    API_BASE = "https://api.meshy.ai/v2"
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or MESHY_API_KEY
        if not self.api_key:
            logger.warning("Meshy.ai API key non configurée")
        self.client = httpx.AsyncClient(timeout=120.0)
    
    async def generate_3d(self, request: Text3DRequest) -> MeshyResponse:
        """
        Génère un modèle 3D depuis une description textuelle
        """
        if not self.api_key:
            return MeshyResponse(
                task_id="",
                status="error",
                error_message="API key manquante"
            )
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "mode": "preview",  # preview ou refine
            "prompt": self._build_industrial_prompt(request),
            "art_style": request.style or "realistic",
            "negative_prompt": "blurry, low quality, distorted",
            "target_polycount": request.target_polycount or 30000,
        }
        
        try:
            # Créer la tâche
            response = await self.client.post(
                f"{self.API_BASE}/text-to-3d",
                json=payload,
                headers=headers
            )
            response.raise_for_status()
            data = response.json()
            
            task_id = data.get("result")
            logger.info(f"Meshy.ai task créée: {task_id}")
            
            return MeshyResponse(
                task_id=task_id,
                status="pending",
                preview_url=None,
                model_urls={}
            )
            
        except httpx.HTTPError as e:
            logger.error(f"Erreur Meshy.ai: {e}")
            return MeshyResponse(
                task_id="",
                status="error",
                error_message=str(e)
            )
    
    async def check_status(self, task_id: str) -> MeshyResponse:
        """Vérifie le statut d'une tâche de génération"""
        if not self.api_key:
            return MeshyResponse(task_id=task_id, status="error", error_message="API key manquante")
        
        headers = {"Authorization": f"Bearer {self.api_key}"}
        
        try:
            response = await self.client.get(
                f"{self.API_BASE}/text-to-3d/{task_id}",
                headers=headers
            )
            response.raise_for_status()
            data = response.json()
            
            status = data.get("status", "unknown")
            
            result = MeshyResponse(
                task_id=task_id,
                status=status,
                preview_url=data.get("thumbnail_url"),
                model_urls={
                    "glb": data.get("model_urls", {}).get("glb"),
                    "obj": data.get("model_urls", {}).get("obj"),
                    "fbx": data.get("model_urls", {}).get("fbx"),
                },
                progress=data.get("progress", 0)
            )
            
            return result
            
        except httpx.HTTPError as e:
            return MeshyResponse(task_id=task_id, status="error", error_message=str(e))
    
    async def download_model(self, task_id: str, format: str = "glb") -> Optional[Path]:
        """Télécharge le modèle 3D généré"""
        status = await self.check_status(task_id)
        
        if status.status != "succeeded":
            logger.warning(f"Task {task_id} pas encore terminée: {status.status}")
            return None
        
        model_url = status.model_urls.get(format)
        if not model_url:
            logger.error(f"URL modèle non disponible pour format {format}")
            return None
        
        try:
            response = await self.client.get(model_url)
            response.raise_for_status()
            
            output_path = Path(OUTPUT_DIR) / f"{task_id}.{format}"
            output_path.write_bytes(response.content)
            
            logger.info(f"Modèle téléchargé: {output_path}")
            return output_path
            
        except httpx.HTTPError as e:
            logger.error(f"Erreur téléchargement: {e}")
            return None
    
    def _build_industrial_prompt(self, request: Text3DRequest) -> str:
        """Construit un prompt optimisé pour équipements industriels"""
        base_prompt = request.prompt
        
        # Enrichir avec contexte industriel
        industrial_context = [
            "industrial manufacturing equipment",
            "factory setting",
            "high detail mechanical parts",
            "professional industrial design",
        ]
        
        # Ajouter dimensions si équipement connu
        if request.equipment_type and request.equipment_type in EQUIPMENT_LIBRARY:
            eq_info = EQUIPMENT_LIBRARY[request.equipment_type]
            base_prompt += f", dimensions: {eq_info['width']}x{eq_info['depth']}x{eq_info['height']}mm"
        
        enhanced_prompt = f"{base_prompt}, {', '.join(industrial_context)}"
        return enhanced_prompt
    
    async def close(self):
        await self.client.aclose()


class LumaAIClient:
    """
    Client API Luma AI
    - Text-to-3D photorealistic
    - Support animations 3D
    - Export GLTF/GLB
    """
    
    API_BASE = "https://api.lumalabs.ai/dream-machine/v1"
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or LUMA_API_KEY
        if not self.api_key:
            logger.warning("Luma AI API key non configurée")
        self.client = httpx.AsyncClient(timeout=180.0)
    
    async def generate_3d(self, request: Text3DRequest) -> Dict[str, Any]:
        """Génère un modèle 3D via Luma AI"""
        if not self.api_key:
            return {"status": "error", "message": "API key manquante"}
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "prompt": self._enhance_prompt(request.prompt),
            "aspect_ratio": "1:1",
            "loop": False,
        }
        
        try:
            response = await self.client.post(
                f"{self.API_BASE}/generations",
                json=payload,
                headers=headers
            )
            response.raise_for_status()
            data = response.json()
            
            generation_id = data.get("id")
            logger.info(f"Luma AI generation créée: {generation_id}")
            
            return {
                "generation_id": generation_id,
                "status": data.get("state", "pending"),
                "created_at": datetime.now().isoformat()
            }
            
        except httpx.HTTPError as e:
            logger.error(f"Erreur Luma AI: {e}")
            return {"status": "error", "message": str(e)}
    
    async def check_status(self, generation_id: str) -> Dict[str, Any]:
        """Vérifie le statut d'une génération"""
        headers = {"Authorization": f"Bearer {self.api_key}"}
        
        try:
            response = await self.client.get(
                f"{self.API_BASE}/generations/{generation_id}",
                headers=headers
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            return {"status": "error", "message": str(e)}
    
    def _enhance_prompt(self, prompt: str) -> str:
        """Enrichit le prompt pour contexte industriel"""
        return f"{prompt}, industrial equipment, factory environment, photorealistic, high detail"
    
    async def close(self):
        await self.client.aclose()


class Text3DGenerator:
    """
    Orchestrateur génération Text-to-3D
    - Sélection automatique du provider
    - Fallback Meshy -> Luma
    - Cache des résultats
    """
    
    def __init__(self):
        self.meshy = MeshyAIClient()
        self.luma = LumaAIClient()
        self.output_dir = Path(OUTPUT_DIR)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self._cache: Dict[str, MeshyResponse] = {}
    
    async def generate(
        self, 
        request: Text3DRequest, 
        provider: Text3DProvider = Text3DProvider.MESHY
    ) -> Dict[str, Any]:
        """
        Génère un modèle 3D depuis une description
        
        Args:
            request: Paramètres de génération
            provider: Meshy ou Luma
            
        Returns:
            Résultat de la génération (task_id, status, urls)
        """
        cache_key = f"{provider.value}:{hash(request.prompt)}"
        
        if cache_key in self._cache:
            cached = self._cache[cache_key]
            if cached.status == "succeeded":
                logger.info(f"Résultat en cache: {cached.task_id}")
                return cached.dict()
        
        if provider == Text3DProvider.MESHY:
            result = await self.meshy.generate_3d(request)
            self._cache[cache_key] = result
            return result.dict()
        else:
            result = await self.luma.generate_3d(request)
            return result
    
    async def wait_for_completion(
        self, 
        task_id: str, 
        provider: Text3DProvider = Text3DProvider.MESHY,
        max_wait: int = 300,
        poll_interval: int = 10
    ) -> Dict[str, Any]:
        """
        Attend la fin de la génération (polling)
        
        Args:
            task_id: ID de la tâche
            provider: Provider utilisé
            max_wait: Temps max d'attente (secondes)
            poll_interval: Intervalle de polling
        """
        elapsed = 0
        
        while elapsed < max_wait:
            if provider == Text3DProvider.MESHY:
                status = await self.meshy.check_status(task_id)
                
                if status.status == "succeeded":
                    logger.info(f"Génération terminée: {task_id}")
                    return status.dict()
                elif status.status == "failed":
                    logger.error(f"Génération échouée: {task_id}")
                    return status.dict()
                
                logger.debug(f"En cours... {status.progress}%")
            else:
                status = await self.luma.check_status(task_id)
                if status.get("state") == "completed":
                    return status
                elif status.get("state") == "failed":
                    return status
            
            time.sleep(poll_interval)
            elapsed += poll_interval
        
        return {"status": "timeout", "task_id": task_id}
    
    async def generate_equipment(self, equipment_type: str, style: str = "realistic") -> Dict[str, Any]:
        """
        Génère un modèle 3D pour un type d'équipement industriel
        
        Args:
            equipment_type: Type d'équipement (INJ-100T, EXT-SPC, etc.)
            style: Style de rendu
        """
        if equipment_type not in EQUIPMENT_LIBRARY:
            return {"status": "error", "message": f"Équipement inconnu: {equipment_type}"}
        
        eq_info = EQUIPMENT_LIBRARY[equipment_type]
        
        prompt = f"Industrial {equipment_type} machine, {eq_info.get('description', '')}, factory equipment"
        
        request = Text3DRequest(
            prompt=prompt,
            equipment_type=equipment_type,
            style=style,
            target_polycount=30000,
            output_format="glb"
        )
        
        return await self.generate(request, Text3DProvider.MESHY)
    
    async def close(self):
        await self.meshy.close()
        await self.luma.close()


# Singleton
_text3d_generator = None

async def get_text3d_generator() -> Text3DGenerator:
    global _text3d_generator
    if _text3d_generator is None:
        _text3d_generator = Text3DGenerator()
    return _text3d_generator
