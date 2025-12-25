"""
Module PDF - Générateurs PDF multiples
Supporte: ReportLab (local), WeasyPrint, CraftMyPDF (API)
"""
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime
from loguru import logger

from src.config import settings


class PDFGenerator(ABC):
    """Interface abstraite pour les générateurs PDF"""
    
    @abstractmethod
    def generate(self, content: Dict[str, Any], output_path: Path) -> Path:
        """Génère un PDF"""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """Vérifie si le générateur est disponible"""
        pass


class ReportLabGenerator(PDFGenerator):
    """Générateur PDF avec ReportLab (fallback local)"""
    
    def __init__(self):
        self._available = None
    
    def is_available(self) -> bool:
        if self._available is None:
            try:
                from reportlab.lib.pagesizes import A4
                from reportlab.pdfgen import canvas
                self._available = True
            except ImportError:
                self._available = False
        return self._available
    
    def generate(self, content: Dict[str, Any], output_path: Path) -> Path:
        """Génère un PDF avec ReportLab"""
        from reportlab.lib.pagesizes import A4, letter
        from reportlab.lib.units import cm, mm
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.colors import HexColor
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
        from reportlab.lib import colors
        
        logger.info(f"Génération PDF ReportLab: {output_path}")
        
        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=A4,
            rightMargin=2*cm,
            leftMargin=2*cm,
            topMargin=2*cm,
            bottomMargin=2*cm
        )
        
        # Styles
        styles = getSampleStyleSheet()
        styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=styles['Title'],
            fontSize=24,
            textColor=HexColor('#1a237e'),
            spaceAfter=30
        ))
        styles.add(ParagraphStyle(
            name='CustomHeading',
            parent=styles['Heading1'],
            fontSize=16,
            textColor=HexColor('#283593'),
            spaceBefore=20,
            spaceAfter=10
        ))
        styles.add(ParagraphStyle(
            name='CustomBody',
            parent=styles['Normal'],
            fontSize=11,
            leading=14
        ))
        
        # Contenu
        story = []
        
        # Titre
        title = content.get('title', 'Document')
        story.append(Paragraph(title, styles['CustomTitle']))
        story.append(Spacer(1, 12))
        
        # Sous-titre / Date
        subtitle = content.get('subtitle', f"Généré le {datetime.now().strftime('%d/%m/%Y')}")
        story.append(Paragraph(subtitle, styles['CustomBody']))
        story.append(Spacer(1, 24))
        
        # Sections
        for section in content.get('sections', []):
            section_title = section.get('title', '')
            section_content = section.get('content', '')
            
            if section_title:
                story.append(Paragraph(section_title, styles['CustomHeading']))
            
            if isinstance(section_content, str):
                story.append(Paragraph(section_content, styles['CustomBody']))
            elif isinstance(section_content, list):
                for item in section_content:
                    story.append(Paragraph(f"• {item}", styles['CustomBody']))
            
            story.append(Spacer(1, 12))
        
        # Tables
        for table_data in content.get('tables', []):
            table_title = table_data.get('title', '')
            if table_title:
                story.append(Paragraph(table_title, styles['CustomHeading']))
            
            data = table_data.get('data', [])
            if data:
                t = Table(data)
                t.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1a237e')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 11),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), HexColor('#f5f5f5')),
                    ('GRID', (0, 0), (-1, -1), 1, colors.grey),
                    ('FONTSIZE', (0, 1), (-1, -1), 10),
                    ('TOPPADDING', (0, 1), (-1, -1), 8),
                    ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
                ]))
                story.append(t)
                story.append(Spacer(1, 12))
        
        doc.build(story)
        return output_path
    
    def generate_catalog_pdf(
        self,
        products: list,
        catalog_name: str,
        output_path: Path,
        include_prices: bool = True,
        style: Optional[Dict] = None
    ) -> Path:
        """Génère un catalogue PDF avec ReportLab"""
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import cm
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.colors import HexColor
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
        from reportlab.lib import colors
        
        style = style or {}
        primary_color = style.get('primary_color', '#1a237e')
        
        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=A4,
            rightMargin=1.5*cm,
            leftMargin=1.5*cm,
            topMargin=2*cm,
            bottomMargin=2*cm
        )
        
        styles = getSampleStyleSheet()
        styles.add(ParagraphStyle(
            name='CatalogTitle',
            parent=styles['Title'],
            fontSize=28,
            textColor=HexColor(primary_color),
            alignment=1,
            spaceAfter=30
        ))
        styles.add(ParagraphStyle(
            name='ProductName',
            parent=styles['Heading2'],
            fontSize=14,
            textColor=HexColor(primary_color),
            spaceBefore=15,
            spaceAfter=5
        ))
        styles.add(ParagraphStyle(
            name='ProductInfo',
            parent=styles['Normal'],
            fontSize=10,
            leading=12
        ))
        styles.add(ParagraphStyle(
            name='Price',
            parent=styles['Normal'],
            fontSize=14,
            textColor=HexColor('#2e7d32'),
            fontName='Helvetica-Bold'
        ))
        
        story = []
        
        # Page de titre
        story.append(Paragraph(catalog_name, styles['CatalogTitle']))
        story.append(Paragraph(
            f"Catalogue Produits - {datetime.now().strftime('%d/%m/%Y')}",
            styles['Normal']
        ))
        story.append(Spacer(1, 40))
        
        # Produits
        for product in products:
            story.append(Paragraph(product.get('name', 'Produit'), styles['ProductName']))
            story.append(Paragraph(f"Réf: {product.get('sku', 'N/A')}", styles['ProductInfo']))
            
            if product.get('description'):
                story.append(Paragraph(product['description'], styles['ProductInfo']))
            
            if include_prices:
                price = product.get('price', 0)
                unit = product.get('unit', 'pièce')
                story.append(Paragraph(f"{price:.2f} € / {unit}", styles['Price']))
            
            # Spécifications
            specs = product.get('specifications', {})
            if specs:
                spec_data = [['Spécification', 'Valeur']]
                for k, v in specs.items():
                    spec_data.append([k, str(v)])
                
                t = Table(spec_data, colWidths=[200, 200])
                t.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), HexColor(primary_color)),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                    ('FONTSIZE', (0, 0), (-1, -1), 9),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                    ('TOPPADDING', (0, 0), (-1, -1), 5),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
                ]))
                story.append(Spacer(1, 10))
                story.append(t)
            
            story.append(Spacer(1, 20))
        
        doc.build(story)
        return output_path


class WeasyPrintGenerator(PDFGenerator):
    """Générateur PDF avec WeasyPrint"""
    
    def __init__(self):
        self._available = None
    
    def is_available(self) -> bool:
        if self._available is None:
            try:
                import weasyprint
                self._available = True
            except ImportError:
                self._available = False
        return self._available
    
    def generate(self, content: Dict[str, Any], output_path: Path) -> Path:
        """Génère un PDF depuis HTML avec WeasyPrint"""
        from weasyprint import HTML, CSS
        
        html_content = content.get('html', '')
        if not html_content:
            html_content = self._content_to_html(content)
        
        css = CSS(string=content.get('css', self._default_css()))
        
        HTML(string=html_content).write_pdf(str(output_path), stylesheets=[css])
        return output_path
    
    def generate_from_html(self, html_content: str, output_path: Path, css: str = None) -> Path:
        """Génère un PDF depuis du HTML"""
        from weasyprint import HTML, CSS
        
        stylesheets = [CSS(string=css)] if css else [CSS(string=self._default_css())]
        HTML(string=html_content).write_pdf(str(output_path), stylesheets=stylesheets)
        return output_path
    
    def _content_to_html(self, content: Dict[str, Any]) -> str:
        """Convertit le contenu en HTML"""
        html = f"""
        <!DOCTYPE html>
        <html>
        <head><meta charset="UTF-8"><title>{content.get('title', 'Document')}</title></head>
        <body>
            <h1>{content.get('title', 'Document')}</h1>
            <p class="subtitle">{content.get('subtitle', '')}</p>
        """
        
        for section in content.get('sections', []):
            html += f"<h2>{section.get('title', '')}</h2>"
            section_content = section.get('content', '')
            if isinstance(section_content, str):
                html += f"<p>{section_content}</p>"
            elif isinstance(section_content, list):
                html += "<ul>"
                for item in section_content:
                    html += f"<li>{item}</li>"
                html += "</ul>"
        
        html += "</body></html>"
        return html
    
    def _default_css(self) -> str:
        return """
        @page { size: A4; margin: 2cm; }
        body { font-family: sans-serif; font-size: 11pt; line-height: 1.4; }
        h1 { color: #1a237e; font-size: 24pt; }
        h2 { color: #283593; font-size: 16pt; margin-top: 20px; }
        .subtitle { color: #666; font-size: 10pt; }
        table { width: 100%; border-collapse: collapse; margin: 10px 0; }
        th { background: #1a237e; color: white; padding: 8px; }
        td { padding: 8px; border: 1px solid #ddd; }
        """


class CraftMyPDFGenerator(PDFGenerator):
    """Générateur PDF avec CraftMyPDF API (2025)"""
    
    def __init__(self):
        self.api_key = settings.craftmypdf_api_key
        self.base_url = settings.craftmypdf_base_url
        self.template_id = settings.craftmypdf_template_id
    
    def is_available(self) -> bool:
        return self.api_key is not None
    
    def generate(self, content: Dict[str, Any], output_path: Path) -> Path:
        """Génère un PDF via CraftMyPDF API"""
        import requests
        
        if not self.is_available():
            raise ValueError("CraftMyPDF API key non configurée")
        
        template_id = content.get('template_id', self.template_id)
        if not template_id:
            raise ValueError("Template ID requis pour CraftMyPDF")
        
        # Préparer les données pour l'API
        payload = {
            "template_id": template_id,
            "data": content.get('data', content),
            "export_type": "pdf",
            "expiration": 60  # URL valide 60 minutes
        }
        
        headers = {
            "X-API-KEY": self.api_key,
            "Content-Type": "application/json"
        }
        
        logger.info(f"Appel CraftMyPDF API - Template: {template_id}")
        
        response = requests.post(
            f"{self.base_url}/create",
            json=payload,
            headers=headers,
            timeout=60
        )
        
        if response.status_code != 200:
            raise Exception(f"Erreur CraftMyPDF: {response.text}")
        
        result = response.json()
        pdf_url = result.get('file')
        
        if not pdf_url:
            raise Exception("URL PDF non retournée par CraftMyPDF")
        
        # Télécharger le PDF
        pdf_response = requests.get(pdf_url, timeout=60)
        output_path.write_bytes(pdf_response.content)
        
        return output_path
    
    def generate_with_merge(
        self,
        products: list,
        template_id: str,
        output_path: Path
    ) -> Path:
        """
        Génère un PDF avec JSON merging (feature 2025)
        Permet de fusionner plusieurs produits en un seul PDF
        """
        import requests
        
        if not self.is_available():
            raise ValueError("CraftMyPDF API key non configurée")
        
        # Préparer les données pour merge
        payload = {
            "template_id": template_id,
            "data": products,  # Liste de produits
            "export_type": "pdf",
            "merge": True,  # Feature JSON merging 2025
            "expiration": 60
        }
        
        headers = {
            "X-API-KEY": self.api_key,
            "Content-Type": "application/json"
        }
        
        response = requests.post(
            f"{self.base_url}/create",
            json=payload,
            headers=headers,
            timeout=120
        )
        
        if response.status_code != 200:
            raise Exception(f"Erreur CraftMyPDF merge: {response.text}")
        
        result = response.json()
        pdf_url = result.get('file')
        
        pdf_response = requests.get(pdf_url, timeout=60)
        output_path.write_bytes(pdf_response.content)
        
        return output_path
    
    def list_templates(self) -> list:
        """Liste les templates disponibles"""
        import requests
        
        if not self.is_available():
            return []
        
        headers = {"X-API-KEY": self.api_key}
        
        response = requests.get(
            f"{self.base_url}/templates",
            headers=headers,
            timeout=30
        )
        
        if response.status_code == 200:
            return response.json().get('templates', [])
        return []


class PDFFactory:
    """Factory pour sélectionner le générateur PDF approprié"""
    
    def __init__(self):
        self.generators = {
            'reportlab': ReportLabGenerator(),
            'weasyprint': WeasyPrintGenerator(),
            'craftmypdf': CraftMyPDFGenerator()
        }
    
    def get_generator(self, engine: str = None) -> PDFGenerator:
        """Retourne le générateur approprié"""
        engine = engine or settings.pdf_engine
        
        if engine in self.generators:
            gen = self.generators[engine]
            if gen.is_available():
                return gen
            logger.warning(f"Générateur {engine} non disponible, fallback...")
        
        # Fallback: essayer dans l'ordre
        for name, gen in self.generators.items():
            if gen.is_available():
                logger.info(f"Utilisation du générateur: {name}")
                return gen
        
        raise RuntimeError("Aucun générateur PDF disponible")
    
    def get_available_engines(self) -> list:
        """Liste les moteurs disponibles"""
        return [name for name, gen in self.generators.items() if gen.is_available()]
