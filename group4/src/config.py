"""
Configuration centralisée pour Group 4 - Business & Catalogue
"""
import os
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Configuration de l'application"""
    
    # === Paths ===
    app_home: Path = Field(default=Path("/app"))
    data_dir: Path = Field(default=Path("/app/data"))
    output_dir: Path = Field(default=Path("/app/output"))
    templates_dir: Path = Field(default=Path("/app/templates"))
    
    # === API ===
    api_host: str = Field(default="0.0.0.0")
    api_port: int = Field(default=8003)
    api_title: str = Field(default="RIBIF - Business & Catalogue")
    api_version: str = Field(default="2.0.0")
    
    # === CraftMyPDF API ===
    craftmypdf_api_key: Optional[str] = Field(default=None, alias="CRAFTMYPDF_API_KEY")
    craftmypdf_template_id: Optional[str] = Field(default=None, alias="CRAFTMYPDF_TEMPLATE_ID")
    craftmypdf_base_url: str = Field(
        default="https://api.craftmypdf.com/v1",
        alias="CRAFTMYPDF_BASE_URL"
    )
    
    # === AI Forecasting (Upmetrics-like) ===
    ai_forecasting_enabled: bool = Field(default=True, alias="AI_FORECASTING_ENABLED")
    openai_api_key: Optional[str] = Field(default=None, alias="OPENAI_API_KEY")
    
    # === PDF Generation ===
    pdf_engine: str = Field(
        default="reportlab",  # reportlab, weasyprint, craftmypdf
        alias="PDF_ENGINE"
    )
    
    # === Streamlit Preview ===
    streamlit_port: int = Field(default=8502)
    streamlit_enabled: bool = Field(default=True)
    
    # === Database ===
    database_url: Optional[str] = Field(default=None, alias="DATABASE_URL")
    
    # === Logging ===
    log_level: str = Field(default="INFO")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"
    
    def setup_directories(self):
        """Crée les répertoires nécessaires"""
        for directory in [self.data_dir, self.output_dir, self.templates_dir]:
            directory.mkdir(parents=True, exist_ok=True)


# Instance globale
settings = Settings()
settings.setup_directories()
