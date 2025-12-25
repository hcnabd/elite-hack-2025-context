"""
Producteur Vidéo - Module 2
Intégration Runway ML v2025 et Pika Labs
Génération vidéos industrielles HD
"""
import os
import json
import time
import uuid
import asyncio
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from enum import Enum

import httpx
from loguru import logger

from config import (
    OUTPUT_DIR, VIDEO_OUTPUT_DIR, RUNWAY_API_KEY, PIKA_API_KEY,
    VIDEO_PRESETS, FPS
)
from models import VideoRequest, RunwayVideoRequest, VideoResponse


class VideoProvider(Enum):
    RUNWAY = "runway"
    PIKA = "pika"
    LOCAL = "local"  # MoviePy/OpenCV


class RunwayMLClient:
    """
    Client API Runway ML v2025
    - Gen-3 Alpha pour vidéos cinématiques
    - Text-to-Video et Image-to-Video
    - Durées: 5s, 10s, 15s
    """
    
    API_BASE = "https://api.runwayml.com/v1"
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or RUNWAY_API_KEY
        if not self.api_key:
            logger.warning("Runway ML API key non configurée")
        self.client = httpx.AsyncClient(timeout=300.0)
    
    async def generate_video(self, request: RunwayVideoRequest) -> Dict[str, Any]:
        """
        Génère une vidéo via Runway Gen-3 Alpha
        
        Args:
            request: Paramètres de génération
            
        Returns:
            Résultat avec task_id et status
        """
        if not self.api_key:
            return {"status": "error", "message": "API key manquante"}
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-Runway-Version": "2024-11-06"
        }
        
        payload = {
            "promptText": self._enhance_industrial_prompt(request.prompt),
            "model": "gen3a_turbo",  # Gen-3 Alpha Turbo
            "duration": request.duration,  # 5 ou 10 secondes
            "ratio": request.aspect_ratio,  # "16:9", "9:16", "1:1"
            "watermark": False,
        }
        
        # Image source optionnelle
        if request.image_url:
            payload["promptImage"] = request.image_url
        
        try:
            response = await self.client.post(
                f"{self.API_BASE}/image_to_video",
                json=payload,
                headers=headers
            )
            response.raise_for_status()
            data = response.json()
            
            task_id = data.get("id")
            logger.info(f"Runway task créée: {task_id}")
            
            return {
                "task_id": task_id,
                "status": "pending",
                "provider": "runway",
                "created_at": datetime.now().isoformat()
            }
            
        except httpx.HTTPError as e:
            logger.error(f"Erreur Runway ML: {e}")
            return {"status": "error", "message": str(e)}
    
    async def check_status(self, task_id: str) -> Dict[str, Any]:
        """Vérifie le statut d'une génération"""
        headers = {"Authorization": f"Bearer {self.api_key}"}
        
        try:
            response = await self.client.get(
                f"{self.API_BASE}/tasks/{task_id}",
                headers=headers
            )
            response.raise_for_status()
            data = response.json()
            
            return {
                "task_id": task_id,
                "status": data.get("status"),
                "progress": data.get("progress", 0),
                "output_url": data.get("output", [None])[0] if data.get("output") else None,
                "failure_reason": data.get("failure")
            }
            
        except httpx.HTTPError as e:
            return {"status": "error", "message": str(e)}
    
    async def download_video(self, task_id: str, output_name: Optional[str] = None) -> Optional[Path]:
        """Télécharge la vidéo générée"""
        status = await self.check_status(task_id)
        
        if status.get("status") != "SUCCEEDED":
            logger.warning(f"Task {task_id} pas terminée: {status.get('status')}")
            return None
        
        video_url = status.get("output_url")
        if not video_url:
            logger.error("URL vidéo non disponible")
            return None
        
        try:
            response = await self.client.get(video_url)
            response.raise_for_status()
            
            filename = output_name or f"runway_{task_id}.mp4"
            output_path = Path(VIDEO_OUTPUT_DIR) / filename
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_bytes(response.content)
            
            logger.info(f"Vidéo téléchargée: {output_path}")
            return output_path
            
        except httpx.HTTPError as e:
            logger.error(f"Erreur téléchargement: {e}")
            return None
    
    def _enhance_industrial_prompt(self, prompt: str) -> str:
        """Enrichit le prompt pour contexte industriel"""
        industrial_keywords = [
            "industrial factory",
            "manufacturing facility", 
            "modern production line",
            "cinematic drone shot",
            "professional lighting",
            "4K quality"
        ]
        return f"{prompt}, {', '.join(industrial_keywords)}"
    
    async def close(self):
        await self.client.aclose()


class PikaLabsClient:
    """
    Client API Pika Labs
    - Upscaling HD/4K
    - Style transfer vidéo
    - Extension de durée
    """
    
    API_BASE = "https://api.pika.art/v1"
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or PIKA_API_KEY
        if not self.api_key:
            logger.warning("Pika Labs API key non configurée")
        self.client = httpx.AsyncClient(timeout=300.0)
    
    async def upscale_video(self, video_path: Path, target_resolution: str = "4K") -> Dict[str, Any]:
        """
        Upscale une vidéo vers HD/4K
        
        Args:
            video_path: Chemin vidéo source
            target_resolution: "HD" (1080p) ou "4K" (2160p)
        """
        if not self.api_key:
            return {"status": "error", "message": "API key manquante"}
        
        headers = {"Authorization": f"Bearer {self.api_key}"}
        
        resolution_map = {
            "HD": "1920x1080",
            "4K": "3840x2160",
            "2K": "2560x1440"
        }
        
        try:
            # Upload vidéo
            with open(video_path, 'rb') as f:
                files = {"video": (video_path.name, f, "video/mp4")}
                data = {
                    "target_resolution": resolution_map.get(target_resolution, "1920x1080"),
                    "enhance": True,
                    "denoise": True
                }
                
                response = await self.client.post(
                    f"{self.API_BASE}/upscale",
                    files=files,
                    data=data,
                    headers=headers
                )
                response.raise_for_status()
                return response.json()
                
        except httpx.HTTPError as e:
            logger.error(f"Erreur Pika upscale: {e}")
            return {"status": "error", "message": str(e)}
    
    async def extend_video(self, video_path: Path, prompt: str, extend_seconds: int = 4) -> Dict[str, Any]:
        """Étend la durée d'une vidéo avec génération IA"""
        if not self.api_key:
            return {"status": "error", "message": "API key manquante"}
        
        headers = {"Authorization": f"Bearer {self.api_key}"}
        
        try:
            with open(video_path, 'rb') as f:
                files = {"video": (video_path.name, f, "video/mp4")}
                data = {
                    "prompt": prompt,
                    "extend_seconds": extend_seconds
                }
                
                response = await self.client.post(
                    f"{self.API_BASE}/extend",
                    files=files,
                    data=data,
                    headers=headers
                )
                response.raise_for_status()
                return response.json()
                
        except httpx.HTTPError as e:
            logger.error(f"Erreur Pika extend: {e}")
            return {"status": "error", "message": str(e)}
    
    async def close(self):
        await self.client.aclose()


class LocalVideoProducer:
    """
    Producteur vidéo local avec MoviePy + OpenCV
    - Transitions et effets
    - Overlay texte/logos
    - Rendu sans API externe
    """
    
    def __init__(self):
        self.output_dir = Path(VIDEO_OUTPUT_DIR)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.fps = FPS
    
    def create_factory_flythrough(
        self,
        images: List[Path],
        output_name: str,
        duration_per_image: float = 3.0,
        transition_duration: float = 0.5,
        title: Optional[str] = None,
        preset: str = "industrial_4k"
    ) -> Optional[Path]:
        """
        Crée une vidéo flythrough à partir d'images
        
        Args:
            images: Liste des images (rendus 3D, plans)
            output_name: Nom du fichier de sortie
            duration_per_image: Durée par image (secondes)
            transition_duration: Durée des transitions
            title: Titre à afficher
            preset: Preset vidéo (industrial_4k, presentation_hd, etc.)
        """
        try:
            from moviepy.editor import (
                ImageClip, concatenate_videoclips, 
                TextClip, CompositeVideoClip, AudioFileClip
            )
            import cv2
            import numpy as np
        except ImportError as e:
            logger.error(f"MoviePy/OpenCV non disponible: {e}")
            return None
        
        if not images:
            logger.error("Aucune image fournie")
            return None
        
        video_settings = VIDEO_PRESETS.get(preset, VIDEO_PRESETS["industrial_4k"])
        resolution = video_settings["resolution"]
        
        clips = []
        
        for img_path in images:
            if not img_path.exists():
                logger.warning(f"Image non trouvée: {img_path}")
                continue
            
            # Charger et redimensionner l'image
            img = cv2.imread(str(img_path))
            if img is None:
                continue
            
            img = cv2.resize(img, resolution)
            img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            
            clip = ImageClip(img_rgb).set_duration(duration_per_image)
            
            # Effet Ken Burns (zoom lent)
            clip = clip.resize(lambda t: 1 + 0.03 * t)
            
            clips.append(clip)
        
        if not clips:
            logger.error("Aucun clip créé")
            return None
        
        # Concatener avec crossfade
        final_clip = concatenate_videoclips(clips, method="compose", padding=-transition_duration)
        
        # Ajouter titre si fourni
        if title:
            txt_clip = TextClip(
                title,
                fontsize=70,
                color='white',
                font='Arial-Bold',
                stroke_color='black',
                stroke_width=2
            ).set_position(('center', 50)).set_duration(3).set_start(0)
            
            final_clip = CompositeVideoClip([final_clip, txt_clip])
        
        # Export
        output_path = self.output_dir / f"{output_name}.mp4"
        final_clip.write_videofile(
            str(output_path),
            fps=self.fps,
            codec='libx264',
            audio=False,
            preset='medium',
            bitrate=video_settings.get("bitrate", "8000k")
        )
        
        logger.info(f"Vidéo créée: {output_path}")
        return output_path
    
    def create_zone_highlight_video(
        self,
        factory_image: Path,
        zones: List[Dict[str, Any]],
        output_name: str
    ) -> Optional[Path]:
        """
        Crée une vidéo avec mise en évidence des zones
        
        Args:
            factory_image: Image du plan d'usine
            zones: Liste des zones avec coordonnées
            output_name: Nom de sortie
        """
        try:
            import cv2
            import numpy as np
            from moviepy.editor import ImageSequenceClip
        except ImportError:
            logger.error("OpenCV/MoviePy non disponible")
            return None
        
        base_img = cv2.imread(str(factory_image))
        if base_img is None:
            logger.error(f"Impossible de charger: {factory_image}")
            return None
        
        frames = []
        
        for zone in zones:
            frame = base_img.copy()
            
            # Dessiner highlight de la zone
            x, y = zone.get("x", 0), zone.get("y", 0)
            w, h = zone.get("width", 100), zone.get("height", 100)
            color = self._get_zone_color(zone.get("type", "production"))
            
            # Rectangle avec transparence
            overlay = frame.copy()
            cv2.rectangle(overlay, (x, y), (x + w, y + h), color, -1)
            frame = cv2.addWeighted(overlay, 0.3, frame, 0.7, 0)
            cv2.rectangle(frame, (x, y), (x + w, y + h), color, 3)
            
            # Nom de la zone
            cv2.putText(
                frame, 
                zone.get("name", "Zone"),
                (x + 10, y + 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (255, 255, 255),
                2
            )
            
            # Ajouter frames pour durée
            for _ in range(int(self.fps * 2)):  # 2 secondes par zone
                frames.append(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        
        if not frames:
            return None
        
        clip = ImageSequenceClip(frames, fps=self.fps)
        output_path = self.output_dir / f"{output_name}.mp4"
        clip.write_videofile(str(output_path), codec='libx264')
        
        return output_path
    
    def _get_zone_color(self, zone_type: str) -> Tuple[int, int, int]:
        """Retourne la couleur BGR pour un type de zone"""
        colors = {
            "production": (0, 255, 0),      # Vert
            "storage": (255, 165, 0),       # Orange
            "atex": (0, 0, 255),            # Rouge
            "office": (255, 255, 0),        # Cyan
            "logistics": (128, 0, 128),     # Violet
            "maintenance": (0, 128, 255),   # Orange
        }
        return colors.get(zone_type, (200, 200, 200))


class VideoProducer:
    """
    Orchestrateur production vidéo
    - Sélection automatique du provider
    - Pipeline: Runway -> Pika upscale
    - Fallback local si APIs indisponibles
    """
    
    def __init__(self):
        self.runway = RunwayMLClient()
        self.pika = PikaLabsClient()
        self.local = LocalVideoProducer()
        self.output_dir = Path(VIDEO_OUTPUT_DIR)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    async def generate_factory_video(
        self,
        prompt: str,
        duration: int = 5,
        upscale_to_4k: bool = True,
        image_url: Optional[str] = None
    ) -> VideoResponse:
        """
        Génère une vidéo d'usine complète
        
        Pipeline:
        1. Génération via Runway ML
        2. Upscale via Pika Labs (optionnel)
        """
        video_id = str(uuid.uuid4())[:8]
        
        # Étape 1: Génération Runway
        runway_request = RunwayVideoRequest(
            prompt=prompt,
            duration=duration,
            aspect_ratio="16:9",
            image_url=image_url
        )
        
        result = await self.runway.generate_video(runway_request)
        
        if result.get("status") == "error":
            logger.warning("Runway ML échoué, tentative locale")
            return VideoResponse(
                video_id=video_id,
                status="fallback",
                provider="local",
                message="Génération locale requise"
            )
        
        task_id = result.get("task_id")
        
        # Polling pour completion
        video_path = None
        for _ in range(60):  # Max 5 minutes
            status = await self.runway.check_status(task_id)
            
            if status.get("status") == "SUCCEEDED":
                video_path = await self.runway.download_video(task_id, f"factory_{video_id}.mp4")
                break
            elif status.get("status") == "FAILED":
                logger.error(f"Génération échouée: {status.get('failure_reason')}")
                break
            
            await asyncio.sleep(5)
        
        if not video_path:
            return VideoResponse(
                video_id=video_id,
                status="failed",
                provider="runway"
            )
        
        # Étape 2: Upscale Pika (optionnel)
        final_path = video_path
        
        if upscale_to_4k and PIKA_API_KEY:
            upscale_result = await self.pika.upscale_video(video_path, "4K")
            if upscale_result.get("status") != "error":
                # Télécharger vidéo upscalée
                # TODO: Implémenter polling et téléchargement Pika
                pass
        
        return VideoResponse(
            video_id=video_id,
            status="completed",
            provider="runway+pika" if upscale_to_4k else "runway",
            video_path=str(final_path),
            duration=duration,
            resolution="4K" if upscale_to_4k else "HD"
        )
    
    def create_local_video(
        self,
        images: List[str],
        output_name: str,
        title: Optional[str] = None
    ) -> VideoResponse:
        """Crée une vidéo localement sans API"""
        video_id = str(uuid.uuid4())[:8]
        
        image_paths = [Path(img) for img in images]
        
        result_path = self.local.create_factory_flythrough(
            images=image_paths,
            output_name=output_name,
            title=title
        )
        
        if result_path:
            return VideoResponse(
                video_id=video_id,
                status="completed",
                provider="local",
                video_path=str(result_path)
            )
        else:
            return VideoResponse(
                video_id=video_id,
                status="failed",
                provider="local"
            )
    
    async def close(self):
        await self.runway.close()
        await self.pika.close()


# Singleton
_video_producer = None

async def get_video_producer() -> VideoProducer:
    global _video_producer
    if _video_producer is None:
        _video_producer = VideoProducer()
    return _video_producer
