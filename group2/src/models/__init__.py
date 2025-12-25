"""
Modèles de données - GROUPE 2 : Modélisation BIM & Visualisation
"""
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
from enum import Enum


class ViewType(str, Enum):
    """Types de vues pour plans"""
    TOP = "top"
    FRONT = "front"
    SIDE = "side"
    SIDE_LEFT = "side_left"
    ISO = "isometric"
    PERSPECTIVE = "perspective"
    SECTION = "section"


class FileFormat(str, Enum):
    """Formats de fichiers supportés"""
    DXF = "dxf"
    DWG = "dwg"
    IFC = "ifc"
    OBJ = "obj"
    GLTF = "gltf"
    GLB = "glb"
    FBX = "fbx"
    STL = "stl"
    PNG = "png"
    MP4 = "mp4"
    WEBM = "webm"


class ZoneType(str, Enum):
    """Types de zones industrielles"""
    PRODUCTION = "production"
    STOCKAGE = "stockage"
    LOGISTIQUE = "logistique"
    UTILITIES = "utilities"
    ATEX = "atex"
    BUREAUX = "bureaux"
    QUALITE = "qualite"


class EquipmentCategory(str, Enum):
    """Catégories d'équipements"""
    INJECTION = "injection"
    EXTRUSION = "extrusion"
    THERMOFORMAGE = "thermoformage"
    PEINTURE = "peinture"
    STOCKAGE = "stockage"
    LOGISTIQUE = "logistique"
    UTILITIES = "utilities"


# ===========================================
# Modèles de requêtes API
# ===========================================
class DWGRequest(BaseModel):
    """Requête de génération plan DWG/DXF"""
    project_name: str = "Plan"
    length: float = Field(..., gt=0, description="Longueur en mm")
    width: float = Field(..., gt=0, description="Largeur en mm")
    height: float = Field(default=5000, gt=0, description="Hauteur en mm")
    zones: List[Dict[str, Any]] = []
    components: List[Dict[str, Any]] = []  # Alias pour équipements/composants
    view_type: ViewType = ViewType.TOP
    scale: str = "1:100"
    include_grid: bool = True
    include_dimensions: bool = True
    zone_type: Optional[ZoneType] = None


class IFCRequest(BaseModel):
    """Requête de génération modèle IFC/BIM"""
    project_name: str
    site_name: str = "Site ALLO MAISON"
    building_name: str = "Usine Production"
    length: float = Field(..., gt=0)
    width: float = Field(..., gt=0)
    height: float = Field(..., gt=0)
    floors: int = 1
    zones: List[Dict[str, Any]] = []
    equipment: List[Dict[str, Any]] = []
    include_mep: bool = True  # Mechanical, Electrical, Plumbing
    include_atex: bool = True


class Text3DRequest(BaseModel):
    """Requête pour génération 3D depuis texte (Meshy/Luma)"""
    prompt: str = Field(..., description="Description textuelle du modèle 3D")
    style: str = "industrial"
    quality: str = "high"  # low, medium, high
    output_format: FileFormat = FileFormat.GLTF
    texture: bool = True
    equipment_type: Optional[str] = None
    target_polycount: Optional[int] = 30000
    provider: Optional[str] = "meshy"  # meshy ou luma


class MeshyResponse(BaseModel):
    """Réponse de l'API Meshy.ai"""
    task_id: str
    status: str  # pending, processing, succeeded, failed
    preview_url: Optional[str] = None
    model_urls: Dict[str, Optional[str]] = {}
    progress: int = 0
    error_message: Optional[str] = None


class VideoRequest(BaseModel):
    """Requête de génération vidéo"""
    prompt: str = Field(..., description="Description de la vidéo")
    duration: int = 5  # secondes
    upscale_to_4k: bool = True
    image_url: Optional[str] = None
    preset: Optional[str] = None  # presentation_4k, presentation_hd, web_preview


class RunwayVideoRequest(BaseModel):
    """Requête pour vidéo via Runway ML"""
    prompt: str = Field(..., description="Description de la vidéo à générer")
    duration: int = 5  # 5 ou 10 secondes
    aspect_ratio: str = "16:9"  # 16:9, 9:16, 1:1
    image_url: Optional[str] = None  # Image source optionnelle
    style: str = "realistic"
    camera_motion: Optional[str] = None  # pan, zoom, orbit


class VideoResponse(BaseModel):
    """Réponse de génération vidéo"""
    video_id: str
    status: str  # pending, processing, completed, failed
    provider: Optional[str] = None
    video_path: Optional[str] = None
    duration: Optional[int] = None
    resolution: Optional[str] = None
    message: Optional[str] = None


class FactoryLayoutRequest(BaseModel):
    """Requête pour layout usine complet"""
    project_name: str
    length: float = Field(..., gt=0, description="Longueur en mm")
    width: float = Field(..., gt=0, description="Largeur en mm")
    zones: List[Dict[str, Any]] = []
    equipment: List[Dict[str, Any]] = []
    include_logistics: bool = True
    include_agv_paths: bool = True
    include_atex: bool = True
    hauteurs: Dict[str, float] = {}
    export_png: bool = False


# ===========================================
# Modèles de réponses
# ===========================================
class RenderResult(BaseModel):
    """Résultat de rendu/génération"""
    filename: str
    filepath: str
    format: str
    size_bytes: int
    created_at: str
    metadata: Dict[str, Any] = {}
    preview_url: Optional[str] = None
    download_url: Optional[str] = None


class BIMModel(BaseModel):
    """Modèle BIM généré"""
    project_id: str
    ifc_filepath: str
    gltf_filepath: Optional[str] = None
    zones: List[Dict[str, Any]]
    equipment_count: int
    total_area_m2: float
    created_at: str
    metadata: Dict[str, Any] = {}


class VideoResult(BaseModel):
    """Résultat vidéo générée"""
    video_id: str
    filepath: str
    format: str
    duration_seconds: float
    resolution: Tuple[int, int]
    fps: int
    size_bytes: int
    created_at: str
    thumbnail_url: Optional[str] = None


# ===========================================
# Modèles internes
# ===========================================
class Equipment(BaseModel):
    """Équipement industriel"""
    equipment_id: str
    name: str
    category: EquipmentCategory
    width: float  # mm
    depth: float  # mm
    height: float  # mm
    position_x: float = 0
    position_y: float = 0
    position_z: float = 0
    rotation: float = 0  # degrés
    zone_id: Optional[str] = None
    atex_compatible: bool = False
    utilities: List[str] = []  # électricité, air_comprimé, eau, etc.


class Zone(BaseModel):
    """Zone de l'usine"""
    zone_id: str
    name: str
    zone_type: ZoneType
    x: float
    y: float
    width: float
    depth: float
    height: float
    is_atex: bool = False
    atex_class: Optional[str] = None  # Zone 1, Zone 2, Zone 21, Zone 22
    equipment: List[str] = []  # IDs des équipements


class Floor(BaseModel):
    """Étage/niveau"""
    floor_id: str
    name: str
    level: int  # 0 = RDC
    height: float
    zones: List[Zone] = []


class Building(BaseModel):
    """Bâtiment"""
    building_id: str
    name: str
    length: float
    width: float
    total_height: float
    floors: List[Floor] = []
    site_id: Optional[str] = None


class Site(BaseModel):
    """Site industriel"""
    site_id: str
    name: str
    address: str
    zone_industrielle: str
    superficie_m2: float
    buildings: List[Building] = []
    andi_code: Optional[str] = None
    aapi_code: Optional[str] = None
