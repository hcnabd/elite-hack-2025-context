"""
API FastAPI - Modélisation BIM & Visualisation
Module 2 - ALLO MAISON DIGITAL
"""
import os
import sys
from pathlib import Path
from typing import Optional, List, Dict, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, BackgroundTasks, UploadFile, File
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
import uvicorn

# Ajouter le chemin src au PYTHONPATH
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import (
    SERVICE_NAME, SERVICE_PORT, API_VERSION, OUTPUT_DIR,
    IMPLANTATION_ZONES, ACTIVITES_RC, EQUIPMENT_LIBRARY
)
from models import (
    DWGRequest, IFCRequest, Text3DRequest, VideoRequest, 
    RunwayVideoRequest, FactoryLayoutRequest, BIMModel
)
from generators import (
    get_dwg_generator, get_ifc_generator, get_text3d_generator,
    Text3DProvider, IFC_AVAILABLE
)
from video import get_video_producer
from renderers import get_blender_renderer, get_threejs_exporter


# === Lifespan ===
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gestion du cycle de vie de l'application"""
    logger.info(f"Démarrage {SERVICE_NAME} v{API_VERSION}")
    logger.info(f"IFC Support: {IFC_AVAILABLE}")
    
    # Créer les dossiers de sortie
    Path(OUTPUT_DIR).mkdir(parents=True, exist_ok=True)
    
    yield
    
    # Cleanup
    logger.info("Arrêt du service")
    
    # Fermer les clients HTTP
    text3d = await get_text3d_generator()
    await text3d.close()
    
    video = await get_video_producer()
    await video.close()


# === Application FastAPI ===
app = FastAPI(
    title=SERVICE_NAME,
    description="API de Modélisation BIM et Visualisation 3D pour usines industrielles ALLO MAISON",
    version=API_VERSION,
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# === Health Check ===
@app.get("/health")
async def health_check():
    """Vérification de santé du service"""
    return {
        "status": "healthy",
        "service": SERVICE_NAME,
        "version": API_VERSION,
        "ifc_available": IFC_AVAILABLE
    }


@app.get("/")
async def root():
    """Page d'accueil de l'API"""
    return {
        "service": SERVICE_NAME,
        "version": API_VERSION,
        "endpoints": {
            "dwg": "/api/v1/dwg",
            "ifc": "/api/v1/ifc",
            "text3d": "/api/v1/text3d",
            "video": "/api/v1/video",
            "render": "/api/v1/render",
            "config": "/api/v1/config"
        }
    }


# === Configuration Endpoints ===
@app.get("/api/v1/config/zones")
async def get_zones():
    """Récupère les zones d'implantation industrielle"""
    return {
        "zones": IMPLANTATION_ZONES,
        "description": "Zones industrielles ANDI/AAPI pour implantation usines"
    }


@app.get("/api/v1/config/activites")
async def get_activites():
    """Récupère les activités industrielles pour RC"""
    return {
        "activites": ACTIVITES_RC,
        "count": len(ACTIVITES_RC),
        "description": "Activités industrielles pour Registre du Commerce"
    }


@app.get("/api/v1/config/equipements")
async def get_equipements():
    """Récupère la bibliothèque d'équipements"""
    return {
        "equipements": EQUIPMENT_LIBRARY,
        "count": len(EQUIPMENT_LIBRARY),
        "categories": list(set(eq.get("category", "autre") for eq in EQUIPMENT_LIBRARY.values()))
    }


# === DWG Endpoints ===
@app.post("/api/v1/dwg/floor-plan")
async def create_floor_plan(request: DWGRequest):
    """Génère un plan d'étage DWG/DXF"""
    generator = get_dwg_generator()
    
    try:
        result = generator.create_floor_plan(request)
        
        return {
            "status": "success",
            "file_path": str(result),
            "format": "dxf",
            "dimensions": {
                "width_mm": request.width,
                "length_mm": request.length
            }
        }
    except Exception as e:
        logger.error(f"Erreur génération DWG: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/dwg/factory-layout")
async def create_factory_layout(request: FactoryLayoutRequest):
    """Génère un layout d'usine complet avec zones et équipements"""
    generator = get_dwg_generator()
    
    try:
        result = generator.create_factory_layout(
            project_name=request.project_name,
            width=request.width,
            length=request.length,
            zones=request.zones,
            equipment=request.equipment,
            include_agv_paths=request.include_agv_paths,
            include_atex=request.include_atex
        )
        
        # Exporter aussi en PNG si demandé
        png_path = None
        if request.export_png:
            png_path = generator.export_to_png(result)
        
        return {
            "status": "success",
            "dxf_path": str(result),
            "png_path": str(png_path) if png_path else None,
            "project": request.project_name,
            "zones_count": len(request.zones),
            "equipment_count": len(request.equipment)
        }
    except Exception as e:
        logger.error(f"Erreur layout usine: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/dwg/download/{filename}")
async def download_dwg(filename: str):
    """Télécharge un fichier DWG/DXF généré"""
    file_path = Path(OUTPUT_DIR) / filename
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Fichier non trouvé")
    
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type="application/dxf"
    )


# === IFC/BIM Endpoints ===
@app.post("/api/v1/ifc/create")
async def create_ifc_model(request: IFCRequest):
    """Génère un modèle IFC/BIM"""
    generator = get_ifc_generator()
    
    try:
        result = generator.create_factory_model(request)
        
        return {
            "status": "success",
            "project_id": result.project_id,
            "ifc_path": result.ifc_filepath,
            "total_area_m2": result.total_area_m2,
            "zones": result.zones,
            "equipment_count": result.equipment_count,
            "metadata": result.metadata
        }
    except Exception as e:
        logger.error(f"Erreur génération IFC: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/ifc/status")
async def ifc_status():
    """Vérifie le statut du support IFC"""
    return {
        "ifc_available": IFC_AVAILABLE,
        "fallback": "json" if not IFC_AVAILABLE else None,
        "schema": "IFC4"
    }


# === Text-to-3D Endpoints ===
@app.post("/api/v1/text3d/generate")
async def generate_3d_model(request: Text3DRequest, background_tasks: BackgroundTasks):
    """Génère un modèle 3D depuis une description textuelle"""
    generator = await get_text3d_generator()
    
    provider = Text3DProvider(request.provider) if request.provider else Text3DProvider.MESHY
    
    try:
        result = await generator.generate(request, provider)
        
        return {
            "status": result.get("status"),
            "task_id": result.get("task_id"),
            "provider": provider.value,
            "message": "Génération démarrée. Utilisez /api/v1/text3d/status/{task_id} pour suivre."
        }
    except Exception as e:
        logger.error(f"Erreur Text-to-3D: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/text3d/status/{task_id}")
async def check_3d_status(task_id: str, provider: str = "meshy"):
    """Vérifie le statut d'une génération 3D"""
    generator = await get_text3d_generator()
    
    prov = Text3DProvider(provider)
    
    result = await generator.wait_for_completion(task_id, prov, max_wait=5, poll_interval=1)
    
    return result


@app.post("/api/v1/text3d/equipment/{equipment_type}")
async def generate_equipment_3d(equipment_type: str, style: str = "realistic"):
    """Génère un modèle 3D pour un type d'équipement"""
    if equipment_type not in EQUIPMENT_LIBRARY:
        raise HTTPException(status_code=404, detail=f"Équipement inconnu: {equipment_type}")
    
    generator = await get_text3d_generator()
    
    result = await generator.generate_equipment(equipment_type, style)
    
    return result


# === Video Endpoints ===
@app.post("/api/v1/video/generate")
async def generate_video(request: VideoRequest):
    """Génère une vidéo de présentation usine"""
    producer = await get_video_producer()
    
    try:
        result = await producer.generate_factory_video(
            prompt=request.prompt,
            duration=request.duration,
            upscale_to_4k=request.upscale_to_4k,
            image_url=request.image_url
        )
        
        return {
            "status": result.status,
            "video_id": result.video_id,
            "provider": result.provider,
            "video_path": result.video_path,
            "resolution": result.resolution
        }
    except Exception as e:
        logger.error(f"Erreur génération vidéo: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/video/local")
async def create_local_video(
    images: List[str],
    output_name: str,
    title: Optional[str] = None
):
    """Crée une vidéo localement à partir d'images"""
    producer = await get_video_producer()
    
    result = producer.create_local_video(images, output_name, title)
    
    return {
        "status": result.status,
        "video_id": result.video_id,
        "video_path": result.video_path
    }


# === Render Endpoints ===
@app.post("/api/v1/render/blender")
async def render_blender(
    blend_file: str,
    output_name: str,
    resolution_x: int = 1920,
    resolution_y: int = 1080,
    samples: int = 128,
    engine: str = "CYCLES"
):
    """Lance un rendu Blender"""
    renderer = get_blender_renderer()
    
    if not renderer.available:
        raise HTTPException(status_code=503, detail="Blender non disponible")
    
    from renderers import RenderSettings
    
    settings = RenderSettings(
        resolution_x=resolution_x,
        resolution_y=resolution_y,
        samples=samples,
        engine=engine
    )
    
    blend_path = Path(blend_file)
    if not blend_path.exists():
        raise HTTPException(status_code=404, detail="Fichier .blend non trouvé")
    
    result = renderer.render_scene(blend_path, output_name, settings)
    
    if result:
        return {
            "status": "success",
            "output_path": str(result),
            "settings": {
                "resolution": f"{resolution_x}x{resolution_y}",
                "samples": samples,
                "engine": engine
            }
        }
    else:
        raise HTTPException(status_code=500, detail="Erreur de rendu")


@app.post("/api/v1/render/threejs-viewer")
async def create_threejs_viewer(model_path: str, title: str = "Visualisation 3D"):
    """Génère un viewer Three.js pour un modèle 3D"""
    exporter = get_threejs_exporter()
    
    result = exporter.generate_viewer_html(model_path, title)
    
    return {
        "status": "success",
        "viewer_path": str(result),
        "model": model_path
    }


# === Utilitaires ===
@app.get("/api/v1/files")
async def list_output_files():
    """Liste les fichiers générés"""
    output_path = Path(OUTPUT_DIR)
    
    files = []
    for f in output_path.iterdir():
        if f.is_file():
            files.append({
                "name": f.name,
                "size_bytes": f.stat().st_size,
                "extension": f.suffix,
                "modified": f.stat().st_mtime
            })
    
    return {
        "files": files,
        "count": len(files),
        "output_dir": str(output_path)
    }


@app.delete("/api/v1/files/{filename}")
async def delete_file(filename: str):
    """Supprime un fichier généré"""
    file_path = Path(OUTPUT_DIR) / filename
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Fichier non trouvé")
    
    file_path.unlink()
    
    return {"status": "deleted", "filename": filename}


# === Point d'entrée ===
if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=SERVICE_PORT,
        reload=True,
        log_level="info"
    )
