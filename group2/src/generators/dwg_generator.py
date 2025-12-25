"""
Générateur de plans DWG/DXF - Module 2
Plans 2D pour usines industrielles ALLO MAISON
"""
import os
import math
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime

import ezdxf
from ezdxf import units
from ezdxf.addons.drawing import matplotlib as dxf_matplotlib
import matplotlib.pyplot as plt
from loguru import logger

from config import (
    OUTPUT_DIR, BIM_LAYERS, EQUIPMENT_LIBRARY,
    FONCIER_REQUIREMENTS, ACTIVITES_RC
)
from models import DWGRequest, ViewType, Equipment, Zone, RenderResult


class DWGGenerator:
    """
    Générateur de plans DWG/DXF
    - Plans d'implantation usine
    - Vues multiples (top, front, side, iso)
    - Cotations automatiques
    - Cartouche normalisé
    """
    
    def __init__(self):
        self.dxf_version = "R2013"
        self.output_dir = Path(OUTPUT_DIR)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        logger.info("DWGGenerator initialisé")
    
    def create_floor_plan(self, request: DWGRequest) -> Path:
        """Crée un plan d'étage DXF complet"""
        logger.info(f"Génération plan: {request.project_name}")
        
        doc = ezdxf.new(self.dxf_version)
        doc.units = units.MM
        
        msp = doc.modelspace()
        
        # Créer les calques selon BIM_LAYERS
        self._create_layers(doc)
        
        # Dessiner le contour principal
        self._draw_outline(msp, request.length, request.width)
        
        # Dessiner la grille si demandé
        if request.include_grid:
            self._draw_grid(msp, request.length, request.width)
        
        # Ajouter les composants/équipements
        for comp in request.components:
            self._draw_component(msp, comp)
        
        # Ajouter les cotations si demandé
        if request.include_dimensions:
            self._add_dimensions(msp, request.length, request.width, request.height)
        
        # Ajouter le cartouche
        self._add_title_block(msp, request)
        
        # Sauvegarder
        filename = f"{request.project_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.dxf"
        filepath = self.output_dir / filename
        doc.saveas(filepath)
        
        logger.info(f"Plan sauvegardé: {filepath}")
        return filepath
    
    def create_factory_layout(
        self,
        project_name: str,
        length: float,
        width: float,
        zones: List[Dict[str, Any]],
        equipment: List[Dict[str, Any]]
    ) -> Path:
        """Crée un plan d'implantation usine complet"""
        logger.info(f"Génération layout usine: {project_name}")
        
        doc = ezdxf.new(self.dxf_version)
        doc.units = units.MM
        msp = doc.modelspace()
        
        self._create_layers(doc)
        
        # Contour bâtiment
        self._draw_outline(msp, length, width)
        
        # Dessiner les zones
        for zone in zones:
            self._draw_zone(msp, zone)
        
        # Dessiner les équipements
        for eq in equipment:
            self._draw_equipment(msp, eq)
        
        # Dessiner les flux logistiques (AGV paths)
        self._draw_agv_paths(msp, zones)
        
        # Légende et cartouche
        self._add_factory_legend(msp, length, zones)
        
        # Sauvegarder
        filename = f"{project_name}_layout_{datetime.now().strftime('%Y%m%d_%H%M%S')}.dxf"
        filepath = self.output_dir / filename
        doc.saveas(filepath)
        
        return filepath
    
    def _create_layers(self, doc):
        """Crée les calques selon la configuration BIM"""
        for layer_name, props in BIM_LAYERS.items():
            doc.layers.add(layer_name, color=props["color"])
        
        # Calques supplémentaires
        doc.layers.add("GRID", color=8)
        doc.layers.add("TITLE_BLOCK", color=7)
        doc.layers.add("ZONES", color=5)
        doc.layers.add("AGV_PATHS", color=6)
    
    def _draw_outline(self, msp, length: float, width: float):
        """Dessine le contour principal du bâtiment"""
        points = [
            (0, 0),
            (length, 0),
            (length, width),
            (0, width),
            (0, 0)
        ]
        msp.add_lwpolyline(
            points, 
            dxfattribs={"layer": "STRUCTURE", "lineweight": 70}
        )
    
    def _draw_grid(self, msp, length: float, width: float, spacing: float = 6000):
        """Dessine la trame structurelle (grille 6m standard)"""
        # Lignes verticales avec labels
        x = 0
        col_letter = ord('A')
        while x <= length:
            msp.add_line(
                (x, -500), (x, width + 500), 
                dxfattribs={"layer": "GRID"}
            )
            # Label colonne
            msp.add_text(
                chr(col_letter),
                dxfattribs={"layer": "GRID", "height": 300}
            ).set_placement((x, -800), align=ezdxf.enums.TextEntityAlignment.CENTER)
            x += spacing
            col_letter += 1
        
        # Lignes horizontales avec labels
        y = 0
        row_num = 1
        while y <= width:
            msp.add_line(
                (-500, y), (length + 500, y), 
                dxfattribs={"layer": "GRID"}
            )
            # Label ligne
            msp.add_text(
                str(row_num),
                dxfattribs={"layer": "GRID", "height": 300}
            ).set_placement((-800, y), align=ezdxf.enums.TextEntityAlignment.CENTER)
            y += spacing
            row_num += 1
    
    def _draw_zone(self, msp, zone: Dict[str, Any]):
        """Dessine une zone de l'usine"""
        x = zone.get("x", 0)
        y = zone.get("y", 0)
        w = zone.get("width", 5000)
        d = zone.get("depth", 5000)
        name = zone.get("name", "Zone")
        zone_type = zone.get("type", "production")
        is_atex = zone.get("is_atex", False)
        
        # Couleur selon type
        layer = "ATEX_ZONES" if is_atex else "ZONES"
        
        # Rectangle de la zone
        points = [(x, y), (x + w, y), (x + w, y + d), (x, y + d), (x, y)]
        msp.add_lwpolyline(points, dxfattribs={"layer": layer, "lineweight": 35})
        
        # Hachures pour zones ATEX
        if is_atex:
            hatch = msp.add_hatch(color=9)
            hatch.paths.add_polyline_path(points)
            hatch.set_pattern_fill("ANSI31", scale=100)
        
        # Label zone
        msp.add_text(
            name,
            dxfattribs={"layer": "ANNOTATIONS", "height": 200}
        ).set_placement((x + w/2, y + d/2), align=ezdxf.enums.TextEntityAlignment.CENTER)
        
        # Symbole ATEX si applicable
        if is_atex:
            self._draw_atex_symbol(msp, x + 200, y + d - 400)
    
    def _draw_atex_symbol(self, msp, x: float, y: float):
        """Dessine le symbole ATEX (Ex dans hexagone)"""
        size = 150
        # Hexagone
        points = []
        for i in range(6):
            angle = math.pi / 3 * i + math.pi / 6
            px = x + size * math.cos(angle)
            py = y + size * math.sin(angle)
            points.append((px, py))
        points.append(points[0])
        msp.add_lwpolyline(points, dxfattribs={"layer": "ATEX_ZONES", "lineweight": 25})
        
        # Texte Ex
        msp.add_text(
            "Ex",
            dxfattribs={"layer": "ATEX_ZONES", "height": 100}
        ).set_placement((x, y), align=ezdxf.enums.TextEntityAlignment.CENTER)
    
    def _draw_equipment(self, msp, equipment: Dict[str, Any]):
        """Dessine un équipement industriel"""
        eq_type = equipment.get("type", "")
        x = equipment.get("x", 0)
        y = equipment.get("y", 0)
        rotation = equipment.get("rotation", 0)
        
        # Récupérer dimensions depuis la bibliothèque
        if eq_type in EQUIPMENT_LIBRARY:
            eq_info = EQUIPMENT_LIBRARY[eq_type]
            w = eq_info["width"]
            h = eq_info["depth"]
            name = eq_info["name"]
        else:
            w = equipment.get("width", 1000)
            h = equipment.get("height", 1000)
            name = equipment.get("name", eq_type)
        
        # Rectangle de l'équipement
        points = [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]
        msp.add_lwpolyline(points, dxfattribs={"layer": "EQUIPMENT", "lineweight": 25})
        
        # Croix diagonale (symbole équipement)
        msp.add_line((x, y), (x + w, y + h), dxfattribs={"layer": "EQUIPMENT"})
        msp.add_line((x + w, y), (x, y + h), dxfattribs={"layer": "EQUIPMENT"})
        
        # Label
        msp.add_text(
            name[:20],
            dxfattribs={"layer": "ANNOTATIONS", "height": 80}
        ).set_placement((x + w/2, y - 150), align=ezdxf.enums.TextEntityAlignment.CENTER)
    
    def _draw_agv_paths(self, msp, zones: List[Dict[str, Any]]):
        """Dessine les chemins AGV/logistiques"""
        # Trouver zone logistique
        logistic_zones = [z for z in zones if z.get("type") == "logistique"]
        
        if not logistic_zones:
            return
        
        # Tracer les allées principales (simplifiées)
        for zone in zones:
            if zone.get("type") == "production":
                x = zone.get("x", 0)
                y = zone.get("y", 0)
                w = zone.get("width", 5000)
                
                # Allée devant la zone
                path_y = y - 2000
                msp.add_line(
                    (x - 1000, path_y), (x + w + 1000, path_y),
                    dxfattribs={"layer": "AGV_PATHS", "linetype": "DASHED"}
                )
                
                # Flèche direction
                msp.add_line(
                    (x + w/2, path_y), (x + w/2 + 500, path_y - 200),
                    dxfattribs={"layer": "AGV_PATHS"}
                )
                msp.add_line(
                    (x + w/2, path_y), (x + w/2 + 500, path_y + 200),
                    dxfattribs={"layer": "AGV_PATHS"}
                )
    
    def _draw_component(self, msp, component: Dict[str, Any]):
        """Dessine un composant générique"""
        x = component.get("x", 0)
        y = component.get("y", 0)
        w = component.get("width", 500)
        h = component.get("height", 500)
        name = component.get("name", "Component")
        
        # Rectangle du composant
        points = [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]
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
        """Ajoute les cotations au plan"""
        # Cotation longueur
        msp.add_linear_dim(
            base=(0, -1500),
            p1=(0, 0),
            p2=(length, 0),
            dimstyle="EZDXF",
            dxfattribs={"layer": "DIMENSIONS"}
        ).render()
        
        # Cotation largeur
        msp.add_linear_dim(
            base=(-1500, 0),
            p1=(0, 0),
            p2=(0, width),
            angle=90,
            dimstyle="EZDXF",
            dxfattribs={"layer": "DIMENSIONS"}
        ).render()
    
    def _add_title_block(self, msp, request: DWGRequest):
        """Ajoute le cartouche normalisé"""
        x_offset = request.length + 2000
        
        tb_width = 3000
        tb_height = 2000
        
        # Cadre du cartouche
        points = [
            (x_offset, 0),
            (x_offset + tb_width, 0),
            (x_offset + tb_width, tb_height),
            (x_offset, tb_height),
            (x_offset, 0)
        ]
        msp.add_lwpolyline(points, dxfattribs={"layer": "TITLE_BLOCK", "lineweight": 35})
        
        # Lignes internes
        msp.add_line(
            (x_offset, tb_height - 400), (x_offset + tb_width, tb_height - 400),
            dxfattribs={"layer": "TITLE_BLOCK"}
        )
        msp.add_line(
            (x_offset, tb_height - 800), (x_offset + tb_width, tb_height - 800),
            dxfattribs={"layer": "TITLE_BLOCK"}
        )
        
        # Logo / Nom entreprise
        msp.add_text(
            "ALLO MAISON",
            dxfattribs={"layer": "TITLE_BLOCK", "height": 150}
        ).set_placement((x_offset + tb_width/2, tb_height - 200), align=ezdxf.enums.TextEntityAlignment.CENTER)
        
        # Nom projet
        msp.add_text(
            f"PROJET: {request.project_name.upper()}",
            dxfattribs={"layer": "TITLE_BLOCK", "height": 100}
        ).set_placement((x_offset + 100, tb_height - 550))
        
        # Échelle
        msp.add_text(
            f"ÉCHELLE: {request.scale}",
            dxfattribs={"layer": "TITLE_BLOCK", "height": 80}
        ).set_placement((x_offset + 100, tb_height - 950))
        
        # Date
        msp.add_text(
            f"DATE: {datetime.now().strftime('%d/%m/%Y')}",
            dxfattribs={"layer": "TITLE_BLOCK", "height": 80}
        ).set_placement((x_offset + 1600, tb_height - 950))
        
        # Dimensions
        msp.add_text(
            f"DIM: {request.length/1000:.1f}m x {request.width/1000:.1f}m x {request.height/1000:.1f}m",
            dxfattribs={"layer": "TITLE_BLOCK", "height": 70}
        ).set_placement((x_offset + 100, tb_height - 1200))
        
        # Surface
        surface_m2 = (request.length * request.width) / 1_000_000
        msp.add_text(
            f"SURFACE: {surface_m2:.0f} m²",
            dxfattribs={"layer": "TITLE_BLOCK", "height": 70}
        ).set_placement((x_offset + 100, tb_height - 1400))
    
    def _add_factory_legend(self, msp, x_offset: float, zones: List[Dict[str, Any]]):
        """Ajoute une légende pour le plan d'usine"""
        legend_x = x_offset + 2000
        legend_y = 0
        
        # Titre légende
        msp.add_text(
            "LÉGENDE",
            dxfattribs={"layer": "ANNOTATIONS", "height": 200}
        ).set_placement((legend_x, legend_y + 4000))
        
        # Éléments de légende
        legend_items = [
            ("━━━", "Structure"),
            ("- - -", "Chemin AGV"),
            ("▨", "Zone ATEX"),
            ("⊠", "Équipement"),
        ]
        
        y = legend_y + 3500
        for symbol, label in legend_items:
            msp.add_text(
                f"{symbol}  {label}",
                dxfattribs={"layer": "ANNOTATIONS", "height": 100}
            ).set_placement((legend_x, y))
            y -= 300
    
    def export_to_png(self, dxf_path: Path, output_path: Path = None, dpi: int = 300) -> Path:
        """Exporte un fichier DXF en PNG"""
        doc = ezdxf.readfile(dxf_path)
        
        if output_path is None:
            output_path = self.output_dir / f"{dxf_path.stem}.png"
        
        fig = plt.figure(figsize=(20, 15))
        ax = fig.add_axes([0, 0, 1, 1])
        
        ctx = dxf_matplotlib.RenderContext(doc)
        out = dxf_matplotlib.MatplotlibBackend(ax)
        dxf_matplotlib.Frontend(ctx, out).draw_layout(doc.modelspace())
        
        fig.savefig(output_path, dpi=dpi, bbox_inches='tight')
        plt.close(fig)
        
        logger.info(f"PNG exporté: {output_path}")
        return output_path


# Singleton
_dwg_generator = None

def get_dwg_generator() -> DWGGenerator:
    """Retourne l'instance singleton du générateur DWG"""
    global _dwg_generator
    if _dwg_generator is None:
        _dwg_generator = DWGGenerator()
    return _dwg_generator
