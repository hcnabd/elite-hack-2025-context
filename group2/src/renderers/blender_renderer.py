"""
Rendu 3D Blender - Module 2
Interface Blender 5.0 pour rendus haute qualité
"""
import os
import json
import subprocess
from pathlib import Path
from typing import Dict, Optional, Any, List
from dataclasses import dataclass

from loguru import logger

from config import OUTPUT_DIR, BLENDER_PATH, RENDER_OUTPUT_DIR


@dataclass
class RenderSettings:
    """Configuration du rendu Blender"""
    resolution_x: int = 3840
    resolution_y: int = 2160
    samples: int = 256
    engine: str = "CYCLES"  # CYCLES, EEVEE, WORKBENCH
    device: str = "GPU"
    output_format: str = "PNG"
    transparent_bg: bool = False
    denoising: bool = True
    film_exposure: float = 1.0
    

class BlenderRenderer:
    """
    Interface Blender 5.0 pour rendus industriels
    - Rendu haute qualité via Cycles
    - Support GPU (CUDA/OptiX/HIP)
    - Rendus batch et animations
    """
    
    def __init__(self, blender_path: Optional[str] = None):
        self.blender_path = blender_path or BLENDER_PATH
        self.output_dir = Path(RENDER_OUTPUT_DIR)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self._check_blender()
    
    def _check_blender(self):
        """Vérifie si Blender est disponible"""
        try:
            result = subprocess.run(
                [self.blender_path, "--version"],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                version = result.stdout.strip().split('\n')[0]
                logger.info(f"Blender disponible: {version}")
                self.available = True
            else:
                logger.warning("Blender non disponible")
                self.available = False
        except (subprocess.SubprocessError, FileNotFoundError):
            logger.warning(f"Blender non trouvé: {self.blender_path}")
            self.available = False
    
    def render_scene(
        self,
        blend_file: Path,
        output_name: str,
        settings: Optional[RenderSettings] = None
    ) -> Optional[Path]:
        """
        Rend une scène Blender
        
        Args:
            blend_file: Fichier .blend
            output_name: Nom du fichier de sortie
            settings: Paramètres de rendu
        """
        if not self.available:
            logger.error("Blender non disponible")
            return None
        
        if not blend_file.exists():
            logger.error(f"Fichier non trouvé: {blend_file}")
            return None
        
        settings = settings or RenderSettings()
        
        output_path = self.output_dir / f"{output_name}.{settings.output_format.lower()}"
        
        # Script Python pour configurer le rendu
        render_script = self._generate_render_script(settings, output_path)
        script_path = self.output_dir / f"_render_{output_name}.py"
        script_path.write_text(render_script)
        
        # Commande Blender
        cmd = [
            self.blender_path,
            "-b", str(blend_file),  # Background mode
            "-P", str(script_path),  # Execute Python script
            "-o", str(output_path.with_suffix('')),  # Output path
            "-F", settings.output_format,
            "-f", "1"  # Render frame 1
        ]
        
        try:
            logger.info(f"Démarrage rendu: {output_name}")
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=3600  # 1h max
            )
            
            if result.returncode == 0:
                logger.info(f"Rendu terminé: {output_path}")
                # Cleanup script
                script_path.unlink(missing_ok=True)
                return output_path
            else:
                logger.error(f"Erreur rendu: {result.stderr}")
                return None
                
        except subprocess.TimeoutExpired:
            logger.error("Timeout rendu Blender")
            return None
    
    def render_animation(
        self,
        blend_file: Path,
        output_name: str,
        frame_start: int = 1,
        frame_end: int = 250,
        settings: Optional[RenderSettings] = None
    ) -> Optional[Path]:
        """
        Rend une animation Blender
        
        Args:
            blend_file: Fichier .blend
            output_name: Nom de sortie
            frame_start: Frame début
            frame_end: Frame fin
            settings: Paramètres de rendu
        """
        if not self.available:
            return None
        
        settings = settings or RenderSettings()
        
        output_dir = self.output_dir / output_name
        output_dir.mkdir(exist_ok=True)
        
        render_script = self._generate_render_script(settings, output_dir / "frame_")
        script_path = self.output_dir / f"_render_anim_{output_name}.py"
        script_path.write_text(render_script)
        
        cmd = [
            self.blender_path,
            "-b", str(blend_file),
            "-P", str(script_path),
            "-o", str(output_dir / "frame_"),
            "-F", settings.output_format,
            "-s", str(frame_start),
            "-e", str(frame_end),
            "-a"  # Render animation
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=7200)
            
            if result.returncode == 0:
                logger.info(f"Animation rendue: {output_dir}")
                script_path.unlink(missing_ok=True)
                return output_dir
            else:
                logger.error(f"Erreur animation: {result.stderr}")
                return None
                
        except subprocess.TimeoutExpired:
            logger.error("Timeout animation Blender")
            return None
    
    def import_and_render_ifc(
        self,
        ifc_file: Path,
        output_name: str,
        camera_views: List[str] = ["front", "top", "isometric"],
        settings: Optional[RenderSettings] = None
    ) -> List[Path]:
        """
        Importe un fichier IFC et génère des rendus
        
        Args:
            ifc_file: Fichier IFC à importer
            output_name: Préfixe de sortie
            camera_views: Vues à rendre
            settings: Paramètres de rendu
        """
        if not self.available:
            return []
        
        settings = settings or RenderSettings()
        results = []
        
        # Script d'import IFC et rendu multi-vues
        import_script = self._generate_ifc_import_script(ifc_file, camera_views, settings)
        script_path = self.output_dir / f"_import_ifc_{output_name}.py"
        script_path.write_text(import_script)
        
        for view in camera_views:
            output_path = self.output_dir / f"{output_name}_{view}.png"
            
            cmd = [
                self.blender_path,
                "-b",  # Background
                "-P", str(script_path),
                "--", view, str(output_path)  # Args passés au script
            ]
            
            try:
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
                
                if result.returncode == 0 and output_path.exists():
                    results.append(output_path)
                    logger.info(f"Vue {view} rendue: {output_path}")
                    
            except subprocess.SubprocessError as e:
                logger.error(f"Erreur vue {view}: {e}")
        
        script_path.unlink(missing_ok=True)
        return results
    
    def _generate_render_script(self, settings: RenderSettings, output_path: Path) -> str:
        """Génère un script Python pour configurer le rendu"""
        return f'''
import bpy

# Configuration du rendu
scene = bpy.context.scene
render = scene.render

# Résolution
render.resolution_x = {settings.resolution_x}
render.resolution_y = {settings.resolution_y}
render.resolution_percentage = 100

# Moteur de rendu
scene.render.engine = "{settings.engine}"

# Paramètres Cycles
if scene.render.engine == "CYCLES":
    cycles = scene.cycles
    cycles.samples = {settings.samples}
    cycles.device = "{settings.device}"
    cycles.use_denoising = {settings.denoising}
    
    # Utiliser GPU si disponible
    prefs = bpy.context.preferences
    cycles_prefs = prefs.addons.get("cycles")
    if cycles_prefs:
        cycles_prefs.preferences.compute_device_type = "CUDA"
        for device in cycles_prefs.preferences.devices:
            device.use = True

# Paramètres EEVEE
if scene.render.engine == "BLENDER_EEVEE":
    eevee = scene.eevee
    eevee.taa_render_samples = {settings.samples}
    eevee.use_bloom = True
    eevee.use_ssr = True

# Format de sortie
render.image_settings.file_format = "{settings.output_format}"
render.filepath = r"{output_path}"

# Fond transparent
render.film_transparent = {settings.transparent_bg}

# Exposition
scene.view_settings.exposure = {settings.film_exposure}

print(f"Configuration rendu terminée: {{render.resolution_x}}x{{render.resolution_y}}")
'''
    
    def _generate_ifc_import_script(
        self, 
        ifc_file: Path, 
        views: List[str],
        settings: RenderSettings
    ) -> str:
        """Génère un script pour import IFC et rendu multi-vues"""
        return f'''
import bpy
import sys
import math

# Arguments: view_name output_path
args = sys.argv[sys.argv.index("--") + 1:]
view_name = args[0] if len(args) > 0 else "isometric"
output_path = args[1] if len(args) > 1 else "/tmp/render.png"

# Reset scene
bpy.ops.wm.read_factory_settings(use_empty=True)

# Import IFC via BlenderBIM Add-on
try:
    bpy.ops.bim.load_project(filepath=r"{ifc_file}")
except:
    # Fallback: import comme geometry
    bpy.ops.import_scene.obj(filepath=r"{ifc_file}") if "{ifc_file}".endswith(".obj") else None

# Créer caméra
bpy.ops.object.camera_add()
camera = bpy.context.object
bpy.context.scene.camera = camera

# Positionner caméra selon la vue
camera_positions = {{
    "front": ((0, -50, 10), (1.5708, 0, 0)),
    "top": ((0, 0, 50), (0, 0, 0)),
    "isometric": ((30, -30, 25), (1.047, 0, 0.785)),
    "side": ((50, 0, 10), (1.5708, 0, 1.5708)),
}}

pos, rot = camera_positions.get(view_name, camera_positions["isometric"])
camera.location = pos
camera.rotation_euler = rot

# Ajouter lumière
bpy.ops.object.light_add(type='SUN', location=(20, -20, 30))
sun = bpy.context.object
sun.data.energy = 5

# Configuration rendu
scene = bpy.context.scene
render = scene.render
render.resolution_x = {settings.resolution_x}
render.resolution_y = {settings.resolution_y}
render.engine = "{settings.engine}"
render.filepath = output_path

if scene.render.engine == "CYCLES":
    scene.cycles.samples = {settings.samples}
    scene.cycles.device = "GPU"

# Rendu
bpy.ops.render.render(write_still=True)
print(f"Rendu sauvegardé: {{output_path}}")
'''


class ThreeJSExporter:
    """
    Exporteur Three.js pour visualisation web
    - Export GLTF/GLB optimisé
    - Génération code Three.js
    - Support React Three Fiber
    """
    
    def __init__(self):
        self.output_dir = Path(OUTPUT_DIR) / "threejs"
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_viewer_html(
        self,
        model_path: str,
        title: str = "Visualisation 3D Usine",
        controls: bool = True,
        animation: bool = True
    ) -> Path:
        """
        Génère une page HTML avec viewer Three.js
        
        Args:
            model_path: Chemin du modèle GLTF/GLB
            title: Titre de la page
            controls: Activer OrbitControls
            animation: Activer auto-rotation
        """
        html_content = f'''<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ overflow: hidden; background: #1a1a2e; }}
        #info {{
            position: absolute;
            top: 10px;
            left: 10px;
            color: white;
            font-family: Arial, sans-serif;
            padding: 10px;
            background: rgba(0,0,0,0.5);
            border-radius: 5px;
            z-index: 100;
        }}
        #loading {{
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            color: white;
            font-size: 24px;
            font-family: Arial;
        }}
    </style>
</head>
<body>
    <div id="info">
        <h3>{title}</h3>
        <p>Clic + Glisser: Rotation</p>
        <p>Scroll: Zoom</p>
        <p>Clic droit: Pan</p>
    </div>
    <div id="loading">Chargement du modèle 3D...</div>
    
    <script type="importmap">
    {{
        "imports": {{
            "three": "https://unpkg.com/three@0.160.0/build/three.module.js",
            "three/addons/": "https://unpkg.com/three@0.160.0/examples/jsm/"
        }}
    }}
    </script>
    
    <script type="module">
        import * as THREE from 'three';
        import {{ OrbitControls }} from 'three/addons/controls/OrbitControls.js';
        import {{ GLTFLoader }} from 'three/addons/loaders/GLTFLoader.js';
        import {{ DRACOLoader }} from 'three/addons/loaders/DRACOLoader.js';
        
        // Scene
        const scene = new THREE.Scene();
        scene.background = new THREE.Color(0x1a1a2e);
        scene.fog = new THREE.Fog(0x1a1a2e, 50, 200);
        
        // Camera
        const camera = new THREE.PerspectiveCamera(
            60, 
            window.innerWidth / window.innerHeight, 
            0.1, 
            1000
        );
        camera.position.set(30, 20, 30);
        
        // Renderer
        const renderer = new THREE.WebGLRenderer({{ antialias: true }});
        renderer.setSize(window.innerWidth, window.innerHeight);
        renderer.setPixelRatio(window.devicePixelRatio);
        renderer.shadowMap.enabled = true;
        renderer.shadowMap.type = THREE.PCFSoftShadowMap;
        renderer.toneMapping = THREE.ACESFilmicToneMapping;
        renderer.toneMappingExposure = 1.0;
        document.body.appendChild(renderer.domElement);
        
        // Controls
        {"const controls = new OrbitControls(camera, renderer.domElement);" if controls else ""}
        {"controls.enableDamping = true;" if controls else ""}
        {"controls.dampingFactor = 0.05;" if controls else ""}
        {"controls.autoRotate = true;" if animation else ""}
        {"controls.autoRotateSpeed = 0.5;" if animation else ""}
        
        // Lights
        const ambientLight = new THREE.AmbientLight(0xffffff, 0.5);
        scene.add(ambientLight);
        
        const directionalLight = new THREE.DirectionalLight(0xffffff, 1);
        directionalLight.position.set(50, 50, 50);
        directionalLight.castShadow = true;
        directionalLight.shadow.mapSize.width = 2048;
        directionalLight.shadow.mapSize.height = 2048;
        scene.add(directionalLight);
        
        // Hemisphere light for industrial look
        const hemiLight = new THREE.HemisphereLight(0xffffff, 0x444444, 0.6);
        hemiLight.position.set(0, 50, 0);
        scene.add(hemiLight);
        
        // Grid
        const gridHelper = new THREE.GridHelper(100, 100, 0x444444, 0x222222);
        scene.add(gridHelper);
        
        // Load model
        const loader = new GLTFLoader();
        const dracoLoader = new DRACOLoader();
        dracoLoader.setDecoderPath('https://unpkg.com/three@0.160.0/examples/jsm/libs/draco/');
        loader.setDRACOLoader(dracoLoader);
        
        loader.load(
            '{model_path}',
            (gltf) => {{
                const model = gltf.scene;
                
                // Center model
                const box = new THREE.Box3().setFromObject(model);
                const center = box.getCenter(new THREE.Vector3());
                model.position.sub(center);
                
                // Scale if needed
                const size = box.getSize(new THREE.Vector3());
                const maxDim = Math.max(size.x, size.y, size.z);
                if (maxDim > 50) {{
                    model.scale.setScalar(50 / maxDim);
                }}
                
                // Enable shadows
                model.traverse((child) => {{
                    if (child.isMesh) {{
                        child.castShadow = true;
                        child.receiveShadow = true;
                    }}
                }});
                
                scene.add(model);
                document.getElementById('loading').style.display = 'none';
                
                // Fit camera to model
                const boundingBox = new THREE.Box3().setFromObject(model);
                const modelSize = boundingBox.getSize(new THREE.Vector3());
                const modelCenter = boundingBox.getCenter(new THREE.Vector3());
                
                camera.position.set(
                    modelCenter.x + modelSize.x,
                    modelCenter.y + modelSize.y,
                    modelCenter.z + modelSize.z
                );
                camera.lookAt(modelCenter);
                {"controls.target.copy(modelCenter);" if controls else ""}
            }},
            (xhr) => {{
                const percent = Math.round((xhr.loaded / xhr.total) * 100);
                document.getElementById('loading').textContent = `Chargement: ${{percent}}%`;
            }},
            (error) => {{
                console.error('Erreur chargement:', error);
                document.getElementById('loading').textContent = 'Erreur de chargement';
            }}
        );
        
        // Resize
        window.addEventListener('resize', () => {{
            camera.aspect = window.innerWidth / window.innerHeight;
            camera.updateProjectionMatrix();
            renderer.setSize(window.innerWidth, window.innerHeight);
        }});
        
        // Animation loop
        function animate() {{
            requestAnimationFrame(animate);
            {"controls.update();" if controls else ""}
            renderer.render(scene, camera);
        }}
        animate();
    </script>
</body>
</html>'''
        
        output_path = self.output_dir / f"viewer_{Path(model_path).stem}.html"
        output_path.write_text(html_content)
        
        logger.info(f"Viewer HTML généré: {output_path}")
        return output_path
    
    def generate_react_component(self, model_path: str) -> str:
        """Génère un composant React Three Fiber"""
        return f'''
import React, {{ Suspense, useRef }} from 'react';
import {{ Canvas, useFrame }} from '@react-three/fiber';
import {{ OrbitControls, useGLTF, Environment, ContactShadows }} from '@react-three/drei';

function Model({{ url, ...props }}) {{
  const {{ scene }} = useGLTF(url);
  const ref = useRef();
  
  useFrame((state) => {{
    ref.current.rotation.y = state.clock.elapsedTime * 0.1;
  }});
  
  return <primitive ref={{ref}} object={{scene}} {{...props}} />;
}}

export default function FactoryViewer() {{
  return (
    <Canvas
      camera={{{{ position: [30, 20, 30], fov: 60 }}}}
      style={{{{ width: '100vw', height: '100vh', background: '#1a1a2e' }}}}
    >
      <ambientLight intensity={{0.5}} />
      <directionalLight position={{[50, 50, 50]}} intensity={{1}} castShadow />
      
      <Suspense fallback={{null}}>
        <Model url="{model_path}" />
        <Environment preset="warehouse" />
        <ContactShadows position={{[0, -0.5, 0]}} opacity={{0.5}} />
      </Suspense>
      
      <OrbitControls autoRotate autoRotateSpeed={{0.5}} />
    </Canvas>
  );
}}
'''


# Singletons
_blender_renderer = None
_threejs_exporter = None

def get_blender_renderer() -> BlenderRenderer:
    global _blender_renderer
    if _blender_renderer is None:
        _blender_renderer = BlenderRenderer()
    return _blender_renderer

def get_threejs_exporter() -> ThreeJSExporter:
    global _threejs_exporter
    if _threejs_exporter is None:
        _threejs_exporter = ThreeJSExporter()
    return _threejs_exporter
