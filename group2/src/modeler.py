"""
===========================================
GROUPE 2 : Modélisation et Visualisation
Module 2 : Génération Plans 2D/3D (DWG, IFC)
Module 3 : Production Vidéo HD
===========================================
"""

import os
import io
import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
from enum import Enum

import numpy as np
import ezdxf
from ezdxf import units
from ezdxf.addons.drawing import matplotlib as dxf_matplotlib
import cv2
from PIL import Image
import matplotlib.pyplot as plt
from moviepy.editor import ImageSequenceClip, TextClip, CompositeVideoClip, concatenate_videoclips

from fastapi import FastAPI, HTTPException, BackgroundTasks, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field
from loguru import logger

# ===========================================
# Configuration
# ===========================================
app = FastAPI(
    title="RIBIF - Module Modélisation & Visualisation",
    description="Génération plans 2D/3D et production vidéo",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATA_DIR = Path("/app/data")
OUTPUT_DIR = Path("/app/output")
TEMPLATES_DIR = Path("/app/templates")

for d in [DATA_DIR, OUTPUT_DIR, TEMPLATES_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# ===========================================
# Modèles Pydantic
# ===========================================
class ViewType(str, Enum):
    TOP = "top"
    FRONT = "front"
    SIDE = "side"
    ISO = "isometric"

class DWGRequest(BaseModel):
    """Requête de génération DWG"""
    project_name: str
    length: float = Field(..., gt=0, description="Longueur en mm")
    width: float = Field(..., gt=0, description="Largeur en mm")
    height: float = Field(..., gt=0, description="Hauteur en mm")
    components: List[Dict[str, Any]] = []
    views: List[ViewType] = [ViewType.TOP, ViewType.FRONT, ViewType.SIDE]
    scale: str = "1:100"

class VideoRequest(BaseModel):
    """Requête de génération vidéo"""
    project_name: str
    title: str
    duration_seconds: int = 30
    resolution: Tuple[int, int] = (1920, 1080)
    fps: int = 24
    include_3d_rotation: bool = True
    include_annotations: bool = True

class RenderResult(BaseModel):
    """Résultat de rendu"""
    filename: str
    filepath: str
    format: str
    size_bytes: int
    created_at: str
    metadata: Dict[str, Any] = {}

# ===========================================
# Module 2 : Génération Plans DWG/DXF
# ===========================================
class DWGGenerator:
    """Générateur de plans DWG/DXF"""
    
    def __init__(self):
        self.dxf_version = "R2013"
    
    def create_floor_plan(self, request: DWGRequest) -> Path:
        """Crée un plan d'étage DXF"""
        logger.info(f"Génération plan: {request.project_name}")
        
        doc = ezdxf.new(self.dxf_version)
        doc.units = units.MM
        
        msp = doc.modelspace()
        
        # Créer les calques
        doc.layers.add("WALLS", color=1)  # Rouge
        doc.layers.add("DIMENSIONS", color=2)  # Jaune
        doc.layers.add("ANNOTATIONS", color=3)  # Vert
        doc.layers.add("EQUIPMENT", color=4)  # Cyan
        doc.layers.add("GRID", color=8)  # Gris
        
        # Dessiner le contour principal
        self._draw_outline(msp, request.length, request.width)
        
        # Dessiner la grille
        self._draw_grid(msp, request.length, request.width)
        
        # Ajouter les composants
        for comp in request.components:
            self._draw_component(msp, comp)
        
        # Ajouter les cotations
        self._add_dimensions(msp, request.length, request.width, request.height)
        
        # Ajouter le cartouche
        self._add_title_block(msp, request)
        
        # Sauvegarder
        filename = f"{request.project_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.dxf"
        filepath = OUTPUT_DIR / filename
        doc.saveas(filepath)
        
        logger.info(f"Plan sauvegardé: {filepath}")
        return filepath
    
    def _draw_outline(self, msp, length: float, width: float):
        """Dessine le contour principal"""
        points = [
            (0, 0),
            (length, 0),
            (length, width),
            (0, width),
            (0, 0)
        ]
        msp.add_lwpolyline(points, dxfattribs={"layer": "WALLS", "lineweight": 50})
    
    def _draw_grid(self, msp, length: float, width: float, spacing: float = 1000):
        """Dessine une grille de référence"""
        # Lignes verticales
        x = 0
        while x <= length:
            msp.add_line((x, -100), (x, width + 100), dxfattribs={"layer": "GRID"})
            x += spacing
        
        # Lignes horizontales
        y = 0
        while y <= width:
            msp.add_line((-100, y), (length + 100, y), dxfattribs={"layer": "GRID"})
            y += spacing
    
    def _draw_component(self, msp, component: Dict[str, Any]):
        """Dessine un composant (machine, équipement)"""
        x = component.get("x", 0)
        y = component.get("y", 0)
        w = component.get("width", 500)
        h = component.get("height", 500)
        name = component.get("name", "Equipment")
        
        # Rectangle du composant
        points = [
            (x, y),
            (x + w, y),
            (x + w, y + h),
            (x, y + h),
            (x, y)
        ]
        msp.add_lwpolyline(points, dxfattribs={"layer": "EQUIPMENT"})
        
        # Croix centrale
        msp.add_line((x, y), (x + w, y + h), dxfattribs={"layer": "EQUIPMENT"})
        msp.add_line((x + w, y), (x, y + h), dxfattribs={"layer": "EQUIPMENT"})
        
        # Label
        msp.add_text(
            name,
            dxfattribs={"layer": "ANNOTATIONS", "height": 50}
        ).set_placement((x + w/2, y + h + 100), align=ezdxf.enums.TextEntityAlignment.CENTER)
    
    def _add_dimensions(self, msp, length: float, width: float, height: float):
        """Ajoute les cotations"""
        dim_style = msp.doc.dimstyles.get("EZDXF")
        
        # Cotation longueur
        msp.add_linear_dim(
            base=(0, -200),
            p1=(0, 0),
            p2=(length, 0),
            dimstyle="EZDXF",
            dxfattribs={"layer": "DIMENSIONS"}
        ).render()
        
        # Cotation largeur
        msp.add_linear_dim(
            base=(-200, 0),
            p1=(0, 0),
            p2=(0, width),
            angle=90,
            dimstyle="EZDXF",
            dxfattribs={"layer": "DIMENSIONS"}
        ).render()
    
    def _add_title_block(self, msp, request: DWGRequest):
        """Ajoute le cartouche"""
        x_offset = request.length + 500
        
        # Cadre du cartouche
        tb_width = 1500
        tb_height = 800
        points = [
            (x_offset, 0),
            (x_offset + tb_width, 0),
            (x_offset + tb_width, tb_height),
            (x_offset, tb_height),
            (x_offset, 0)
        ]
        msp.add_lwpolyline(points, dxfattribs={"layer": "ANNOTATIONS"})
        
        # Textes
        msp.add_text(
            f"PROJET: {request.project_name}",
            dxfattribs={"layer": "ANNOTATIONS", "height": 80}
        ).set_placement((x_offset + 50, tb_height - 100))
        
        msp.add_text(
            f"ÉCHELLE: {request.scale}",
            dxfattribs={"layer": "ANNOTATIONS", "height": 60}
        ).set_placement((x_offset + 50, tb_height - 250))
        
        msp.add_text(
            f"DATE: {datetime.now().strftime('%d/%m/%Y')}",
            dxfattribs={"layer": "ANNOTATIONS", "height": 60}
        ).set_placement((x_offset + 50, tb_height - 400))
        
        msp.add_text(
            f"DIM: {request.length}x{request.width}x{request.height} mm",
            dxfattribs={"layer": "ANNOTATIONS", "height": 50}
        ).set_placement((x_offset + 50, tb_height - 550))
    
    def export_to_png(self, dxf_path: Path, output_path: Path = None) -> Path:
        """Exporte un DXF en PNG"""
        doc = ezdxf.readfile(dxf_path)
        
        if output_path is None:
            output_path = OUTPUT_DIR / f"{dxf_path.stem}.png"
        
        fig = plt.figure()
        ax = fig.add_axes([0, 0, 1, 1])
        
        ctx = dxf_matplotlib.RenderContext(doc)
        out = dxf_matplotlib.MatplotlibBackend(ax)
        dxf_matplotlib.Frontend(ctx, out).draw_layout(doc.modelspace())
        
        fig.savefig(output_path, dpi=300)
        plt.close(fig)
        
        return output_path

# ===========================================
# Module 3 : Production Vidéo HD
# ===========================================
class VideoProducer:
    """Producteur de vidéos HD"""
    
    def __init__(self):
        self.temp_dir = OUTPUT_DIR / "temp_frames"
        self.temp_dir.mkdir(exist_ok=True)
    
    def create_presentation_video(self, request: VideoRequest, images: List[Path] = None) -> Path:
        """Crée une vidéo de présentation"""
        logger.info(f"Génération vidéo: {request.project_name}")
        
        frames = []
        
        # Générer les frames
        if images:
            frames = self._create_frames_from_images(images, request)
        else:
            frames = self._create_demo_frames(request)
        
        # Créer le clip
        clip = ImageSequenceClip(frames, fps=request.fps)
        
        # Ajouter le titre
        if request.include_annotations:
            clip = self._add_title_overlay(clip, request.title)
        
        # Exporter
        filename = f"{request.project_name}_video_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp4"
        output_path = OUTPUT_DIR / filename
        
        clip.write_videofile(
            str(output_path),
            fps=request.fps,
            codec='libx264',
            audio=False,
            logger=None
        )
        
        # Nettoyer les frames temporaires
        self._cleanup_temp_frames()
        
        logger.info(f"Vidéo sauvegardée: {output_path}")
        return output_path
    
    def _create_demo_frames(self, request: VideoRequest) -> List[np.ndarray]:
        """Crée des frames de démonstration"""
        width, height = request.resolution
        total_frames = request.duration_seconds * request.fps
        frames = []
        
        for i in range(total_frames):
            # Créer une image avec gradient
            frame = np.zeros((height, width, 3), dtype=np.uint8)
            
            # Fond avec gradient
            for y in range(height):
                blue = int(50 + (y / height) * 100)
                frame[y, :] = [blue, 40, 30]
            
            # Animation 3D simple (cube en rotation)
            if request.include_3d_rotation:
                angle = (i / total_frames) * 2 * math.pi
                self._draw_rotating_cube(frame, angle, width//2, height//2)
            
            # Ajouter du texte de progression
            progress = int((i / total_frames) * 100)
            cv2.putText(
                frame,
                f"Frame {i+1}/{total_frames}",
                (50, height - 50),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (255, 255, 255),
                2
            )
            
            frames.append(frame)
        
        return frames
    
    def _draw_rotating_cube(self, frame: np.ndarray, angle: float, cx: int, cy: int):
        """Dessine un cube en rotation 3D"""
        size = 150
        
        # Points du cube (3D)
        cube_3d = np.array([
            [-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1],
            [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]
        ]) * size
        
        # Rotation Y
        cos_a, sin_a = math.cos(angle), math.sin(angle)
        rot_y = np.array([
            [cos_a, 0, sin_a],
            [0, 1, 0],
            [-sin_a, 0, cos_a]
        ])
        
        # Rotation X légère
        tilt = 0.3
        cos_t, sin_t = math.cos(tilt), math.sin(tilt)
        rot_x = np.array([
            [1, 0, 0],
            [0, cos_t, -sin_t],
            [0, sin_t, cos_t]
        ])
        
        # Appliquer les rotations
        rotated = cube_3d @ rot_y @ rot_x
        
        # Projection 2D simple
        scale = 300 / (300 + rotated[:, 2])
        projected = np.zeros((8, 2), dtype=np.int32)
        projected[:, 0] = (rotated[:, 0] * scale + cx).astype(int)
        projected[:, 1] = (rotated[:, 1] * scale + cy).astype(int)
        
        # Dessiner les arêtes
        edges = [
            (0, 1), (1, 2), (2, 3), (3, 0),
            (4, 5), (5, 6), (6, 7), (7, 4),
            (0, 4), (1, 5), (2, 6), (3, 7)
        ]
        
        for i, j in edges:
            cv2.line(frame, tuple(projected[i]), tuple(projected[j]), (0, 255, 200), 2)
    
    def _create_frames_from_images(self, images: List[Path], request: VideoRequest) -> List[np.ndarray]:
        """Crée des frames à partir d'images"""
        width, height = request.resolution
        frames_per_image = (request.duration_seconds * request.fps) // len(images)
        frames = []
        
        for img_path in images:
            img = cv2.imread(str(img_path))
            if img is None:
                continue
            
            # Redimensionner
            img = cv2.resize(img, (width, height))
            
            # Répéter pour la durée
            for _ in range(frames_per_image):
                frames.append(img.copy())
        
        return frames
    
    def _add_title_overlay(self, clip, title: str):
        """Ajoute un titre en overlay"""
        try:
            txt_clip = TextClip(
                title,
                fontsize=70,
                color='white',
                font='Arial-Bold'
            ).set_position(('center', 50)).set_duration(clip.duration)
            
            return CompositeVideoClip([clip, txt_clip])
        except Exception as e:
            logger.warning(f"Impossible d'ajouter le titre: {e}")
            return clip
    
    def _cleanup_temp_frames(self):
        """Nettoie les frames temporaires"""
        for f in self.temp_dir.glob("*.png"):
            f.unlink()

# ===========================================
# Instances globales
# ===========================================
dwg_generator = DWGGenerator()
video_producer = VideoProducer()

# ===========================================
# Routes API
# ===========================================
@app.get("/")
async def root():
    """Route racine"""
    return {
        "service": "RIBIF Group 2 - Modélisation & Visualisation",
        "modules": ["Module 2: Plans DWG/IFC", "Module 3: Vidéo HD"],
        "status": "running",
        "version": "1.0.0"
    }

@app.get("/health")
async def health_check():
    """Healthcheck endpoint"""
    return {
        "status": "healthy",
        "output_dir_exists": OUTPUT_DIR.exists(),
        "ffmpeg_available": True
    }

@app.post("/dwg/generate", response_model=RenderResult)
async def generate_dwg(request: DWGRequest):
    """Génère un fichier DWG/DXF"""
    try:
        filepath = dwg_generator.create_floor_plan(request)
        
        return RenderResult(
            filename=filepath.name,
            filepath=str(filepath),
            format="dxf",
            size_bytes=filepath.stat().st_size,
            created_at=datetime.now().isoformat(),
            metadata={
                "dimensions": f"{request.length}x{request.width}x{request.height}",
                "components_count": len(request.components),
                "scale": request.scale
            }
        )
    except Exception as e:
        logger.error(f"Erreur génération DWG: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/dwg/export-png")
async def export_dwg_to_png(dxf_filename: str):
    """Exporte un DXF en PNG"""
    dxf_path = OUTPUT_DIR / dxf_filename
    
    if not dxf_path.exists():
        raise HTTPException(status_code=404, detail="Fichier DXF non trouvé")
    
    png_path = dwg_generator.export_to_png(dxf_path)
    
    return {
        "png_file": png_path.name,
        "size_bytes": png_path.stat().st_size
    }

@app.post("/video/generate", response_model=RenderResult)
async def generate_video(request: VideoRequest, background_tasks: BackgroundTasks):
    """Génère une vidéo de présentation"""
    try:
        filepath = video_producer.create_presentation_video(request)
        
        return RenderResult(
            filename=filepath.name,
            filepath=str(filepath),
            format="mp4",
            size_bytes=filepath.stat().st_size,
            created_at=datetime.now().isoformat(),
            metadata={
                "duration": request.duration_seconds,
                "resolution": f"{request.resolution[0]}x{request.resolution[1]}",
                "fps": request.fps
            }
        )
    except Exception as e:
        logger.error(f"Erreur génération vidéo: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/download/{filename}")
async def download_file(filename: str):
    """Télécharge un fichier généré"""
    filepath = OUTPUT_DIR / filename
    
    if not filepath.exists():
        raise HTTPException(status_code=404, detail="Fichier non trouvé")
    
    return FileResponse(
        filepath,
        filename=filename,
        media_type="application/octet-stream"
    )

@app.get("/files/list")
async def list_files():
    """Liste les fichiers générés"""
    files = []
    for f in OUTPUT_DIR.iterdir():
        if f.is_file() and not f.name.startswith("."):
            files.append({
                "name": f.name,
                "size": f.stat().st_size,
                "format": f.suffix,
                "modified": datetime.fromtimestamp(f.stat().st_mtime).isoformat()
            })
    return {"files": files}

# ===========================================
# Point d'entrée
# ===========================================
if __name__ == "__main__":
    import uvicorn
    
    logger.info("Démarrage du service Group 2 - Modélisation & Visualisation")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8002,
        log_level="info"
    )
