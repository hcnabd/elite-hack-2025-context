"""
Générateur IFC/BIM - Module 2
Modèles BIM pour usines industrielles ALLO MAISON
Support ifcopenshell + fallback Blender
"""
import os
import json
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime

from loguru import logger

from config import (
    OUTPUT_DIR, IFC_SCHEMA, IFC_APPLICATION, IFC_VERSION,
    BIM_LAYERS, EQUIPMENT_LIBRARY, FONCIER_REQUIREMENTS
)
from models import IFCRequest, BIMModel, Zone, Equipment, ZoneType

# Import conditionnel ifcopenshell
try:
    import ifcopenshell
    import ifcopenshell.api
    IFC_AVAILABLE = True
    logger.info("ifcopenshell disponible pour génération IFC native")
except ImportError:
    IFC_AVAILABLE = False
    logger.warning("ifcopenshell non disponible, fallback JSON/Blender")


class IFCGenerator:
    """
    Générateur de modèles IFC/BIM
    - Export IFC4 natif via ifcopenshell
    - Support zones ATEX, hauteurs XXL
    - Intégration équipements industriels
    - Fallback JSON pour Blender si ifcopenshell absent
    """
    
    def __init__(self):
        self.output_dir = Path(OUTPUT_DIR)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.schema = IFC_SCHEMA
        logger.info(f"IFCGenerator initialisé - Schema: {self.schema}")
    
    def create_factory_model(self, request: IFCRequest) -> BIMModel:
        """Crée un modèle BIM complet de l'usine"""
        logger.info(f"Génération modèle BIM: {request.project_name}")
        
        project_id = str(uuid.uuid4())[:8]
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        if IFC_AVAILABLE:
            ifc_path = self._create_ifc_native(request, project_id, timestamp)
        else:
            ifc_path = self._create_ifc_fallback(request, project_id, timestamp)
        
        # Calculer surface totale
        total_area = (request.length * request.width) / 1_000_000  # mm² -> m²
        
        return BIMModel(
            project_id=project_id,
            ifc_filepath=str(ifc_path),
            zones=[z for z in request.zones],
            equipment_count=len(request.equipment),
            total_area_m2=total_area,
            created_at=datetime.now().isoformat(),
            metadata={
                "schema": self.schema,
                "application": IFC_APPLICATION,
                "floors": request.floors,
                "include_mep": request.include_mep,
                "include_atex": request.include_atex,
            }
        )
    
    def _create_ifc_native(self, request: IFCRequest, project_id: str, timestamp: str) -> Path:
        """Crée un fichier IFC natif avec ifcopenshell"""
        model = ifcopenshell.api.run("project.create_file", version=self.schema)
        
        # Projet
        project = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcProject", name=request.project_name)
        
        # Unités (mm)
        ifcopenshell.api.run("unit.assign_unit", model, length={"is_metric": True, "raw": "MILLIMETER"})
        
        # Contexte géométrique
        context = ifcopenshell.api.run("context.add_context", model, context_type="Model")
        body = ifcopenshell.api.run("context.add_context", model, context_type="Model", context_identifier="Body", target_view="MODEL_VIEW", parent=context)
        
        # Site
        site = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcSite", name=request.site_name)
        ifcopenshell.api.run("aggregate.assign_object", model, relating_object=project, product=site)
        
        # Bâtiment
        building = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcBuilding", name=request.building_name)
        ifcopenshell.api.run("aggregate.assign_object", model, relating_object=site, product=building)
        
        # Étages
        floor_height = request.height / request.floors if request.floors > 0 else request.height
        
        for floor_num in range(request.floors):
            storey = ifcopenshell.api.run(
                "root.create_entity", model, 
                ifc_class="IfcBuildingStorey", 
                name=f"Niveau {floor_num}" if floor_num > 0 else "RDC"
            )
            ifcopenshell.api.run("aggregate.assign_object", model, relating_object=building, product=storey)
            
            # Placer l'étage à la bonne élévation
            ifcopenshell.api.run("geometry.edit_object_placement", model, product=storey, matrix=self._create_placement_matrix(0, 0, floor_num * floor_height))
            
            # Ajouter dalle
            self._add_slab(model, storey, body, request.length, request.width, 300)  # 300mm épaisseur
        
        # Ajouter les zones
        for zone_data in request.zones:
            self._add_zone_to_model(model, building, body, zone_data)
        
        # Ajouter les équipements
        for eq_data in request.equipment:
            self._add_equipment_to_model(model, building, body, eq_data)
        
        # Sauvegarder
        filename = f"{request.project_name}_{timestamp}.ifc"
        filepath = self.output_dir / filename
        model.write(str(filepath))
        
        logger.info(f"Modèle IFC sauvegardé: {filepath}")
        return filepath
    
    def _create_ifc_fallback(self, request: IFCRequest, project_id: str, timestamp: str) -> Path:
        """Crée un fichier JSON compatible pour import Blender"""
        logger.warning("Utilisation du fallback JSON pour BIM")
        
        model_data = {
            "schema": self.schema,
            "project": {
                "id": project_id,
                "name": request.project_name,
                "application": IFC_APPLICATION,
                "created": datetime.now().isoformat(),
            },
            "site": {
                "name": request.site_name,
            },
            "building": {
                "name": request.building_name,
                "dimensions": {
                    "length_mm": request.length,
                    "width_mm": request.width,
                    "height_mm": request.height,
                },
                "floors": request.floors,
            },
            "zones": request.zones,
            "equipment": request.equipment,
            "settings": {
                "include_mep": request.include_mep,
                "include_atex": request.include_atex,
            }
        }
        
        filename = f"{request.project_name}_{timestamp}_bim.json"
        filepath = self.output_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(model_data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Modèle JSON (fallback) sauvegardé: {filepath}")
        return filepath
    
    def _create_placement_matrix(self, x: float, y: float, z: float) -> list:
        """Crée une matrice de placement 4x4"""
        return [
            [1.0, 0.0, 0.0, x],
            [0.0, 1.0, 0.0, y],
            [0.0, 0.0, 1.0, z],
            [0.0, 0.0, 0.0, 1.0]
        ]
    
    def _add_slab(self, model, storey, context, length: float, width: float, thickness: float):
        """Ajoute une dalle"""
        if not IFC_AVAILABLE:
            return
        
        slab = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcSlab", name="Dalle")
        ifcopenshell.api.run("spatial.assign_container", model, relating_structure=storey, product=slab)
        
        # Géométrie simplifiée (rectangle extrudé)
        # Note: géométrie complète nécessite ifcopenshell.api.run("geometry.add_slab_representation")
    
    def _add_zone_to_model(self, model, building, context, zone_data: Dict[str, Any]):
        """Ajoute une zone au modèle IFC"""
        if not IFC_AVAILABLE:
            return
        
        zone_name = zone_data.get("name", "Zone")
        zone_type = zone_data.get("type", "production")
        is_atex = zone_data.get("is_atex", False)
        
        # Créer IfcSpace pour la zone
        space = ifcopenshell.api.run(
            "root.create_entity", model,
            ifc_class="IfcSpace",
            name=zone_name
        )
        
        # Ajouter propriétés ATEX si applicable
        if is_atex:
            pset = ifcopenshell.api.run("pset.add_pset", model, product=space, name="Pset_ATEX")
            ifcopenshell.api.run("pset.edit_pset", model, pset=pset, properties={
                "IsATEX": True,
                "ATEXClass": zone_data.get("atex_class", "Zone 2"),
                "ExplosionRisk": True
            })
    
    def _add_equipment_to_model(self, model, building, context, eq_data: Dict[str, Any]):
        """Ajoute un équipement au modèle IFC"""
        if not IFC_AVAILABLE:
            return
        
        eq_type = eq_data.get("type", "")
        eq_name = eq_data.get("name", eq_type)
        
        # Créer IfcBuildingElementProxy pour l'équipement
        equipment = ifcopenshell.api.run(
            "root.create_entity", model,
            ifc_class="IfcBuildingElementProxy",
            name=eq_name
        )
        
        # Propriétés équipement
        if eq_type in EQUIPMENT_LIBRARY:
            eq_info = EQUIPMENT_LIBRARY[eq_type]
            pset = ifcopenshell.api.run("pset.add_pset", model, product=equipment, name="Pset_Equipment")
            ifcopenshell.api.run("pset.edit_pset", model, pset=pset, properties={
                "EquipmentType": eq_type,
                "Width": eq_info["width"],
                "Depth": eq_info["depth"],
                "Height": eq_info["height"],
            })
    
    def export_to_gltf(self, ifc_path: Path) -> Optional[Path]:
        """Exporte un fichier IFC vers GLTF (via Blender ou ifcopenshell)"""
        if not IFC_AVAILABLE:
            logger.warning("Export GLTF non disponible sans ifcopenshell")
            return None
        
        # TODO: Implémenter conversion IFC -> GLTF via ifcopenshell ou Blender
        logger.info("Export GLTF: fonctionnalité en développement")
        return None


class BlenderBIMGenerator:
    """
    Générateur BIM via Blender API (bpy)
    Utilisé comme fallback ou pour rendus haute qualité
    """
    
    def __init__(self):
        self.output_dir = Path(OUTPUT_DIR)
        self.blender_available = self._check_blender()
    
    def _check_blender(self) -> bool:
        """Vérifie si Blender/bpy est disponible"""
        try:
            import bpy
            logger.info("Blender Python API (bpy) disponible")
            return True
        except ImportError:
            logger.warning("Blender bpy non disponible")
            return False
    
    def create_factory_3d(self, json_path: Path) -> Optional[Path]:
        """Crée un modèle 3D depuis le JSON BIM"""
        if not self.blender_available:
            return None
        
        import bpy
        
        # Charger les données
        with open(json_path, 'r') as f:
            data = json.load(f)
        
        # Reset scene
        bpy.ops.wm.read_factory_settings(use_empty=True)
        
        # Créer le bâtiment
        building = data.get("building", {})
        dims = building.get("dimensions", {})
        length = dims.get("length_mm", 50000) / 1000  # mm -> m pour Blender
        width = dims.get("width_mm", 30000) / 1000
        height = dims.get("height_mm", 10000) / 1000
        
        # Dalle
        bpy.ops.mesh.primitive_cube_add(size=1, location=(length/2, width/2, -0.15))
        slab = bpy.context.active_object
        slab.name = "Dalle"
        slab.scale = (length, width, 0.3)
        
        # Murs (simplifiés)
        wall_thickness = 0.3
        # Mur Nord
        bpy.ops.mesh.primitive_cube_add(size=1, location=(length/2, width, height/2))
        wall = bpy.context.active_object
        wall.name = "Mur_Nord"
        wall.scale = (length, wall_thickness, height)
        
        # Exporter
        output_path = self.output_dir / f"{data['project']['name']}.glb"
        bpy.ops.export_scene.gltf(filepath=str(output_path), export_format='GLB')
        
        logger.info(f"Modèle 3D exporté: {output_path}")
        return output_path


# Singletons
_ifc_generator = None
_blender_generator = None

def get_ifc_generator() -> IFCGenerator:
    global _ifc_generator
    if _ifc_generator is None:
        _ifc_generator = IFCGenerator()
    return _ifc_generator

def get_blender_generator() -> BlenderBIMGenerator:
    global _blender_generator
    if _blender_generator is None:
        _blender_generator = BlenderBIMGenerator()
    return _blender_generator
