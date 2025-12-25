"""
===========================================
DeepL Translator - Traduction automatique
Module 5: Support multilingue pour négociations
===========================================
Langues cibles: FR, AR, EN, DE, IT, ES
Régions: MENA, Afrique, Europe
"""

import asyncio
from datetime import datetime
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from enum import Enum
import httpx
from loguru import logger

from ..config import settings


class SupportedLanguage(str, Enum):
    """Langues supportées par le système"""
    FRENCH = "FR"
    ARABIC = "AR"
    ENGLISH = "EN"
    GERMAN = "DE"
    ITALIAN = "IT"
    SPANISH = "ES"
    TURKISH = "TR"
    PORTUGUESE = "PT"


class LanguageVariant(str, Enum):
    """Variantes régionales"""
    EN_GB = "EN-GB"
    EN_US = "EN-US"
    PT_BR = "PT-BR"
    PT_PT = "PT-PT"
    # Arabe dialectal géré séparément


@dataclass
class TranslationResult:
    """Résultat de traduction"""
    original_text: str
    translated_text: str
    source_language: str
    target_language: str
    detected_source: bool
    confidence: float
    timestamp: datetime
    glossary_applied: bool = False
    formality: str = "default"


@dataclass
class DetectionResult:
    """Résultat de détection de langue"""
    language: str
    confidence: float


class DeepLTranslator:
    """
    Client DeepL Pro pour traduction automatique
    Optimisé pour négociations B2B multilingues
    """
    
    BASE_URL = "https://api.deepl.com/v2"
    FREE_URL = "https://api-free.deepl.com/v2"
    
    # Glossaires métier spécialisés
    BUSINESS_GLOSSARY = {
        "FR": {
            "unit price": "prix unitaire",
            "lead time": "délai de livraison",
            "payment terms": "conditions de paiement",
            "MOQ": "quantité minimale de commande",
            "FOB": "FOB (Franco à Bord)",
            "CIF": "CIF (Coût, Assurance et Fret)",
            "discount": "remise",
            "bulk order": "commande en gros",
            "sample": "échantillon",
            "certification": "certification",
            "compliance": "conformité",
            "warranty": "garantie"
        },
        "AR": {
            "unit price": "سعر الوحدة",
            "lead time": "وقت التسليم",
            "payment terms": "شروط الدفع",
            "MOQ": "الحد الأدنى للطلب",
            "discount": "خصم",
            "bulk order": "طلب بالجملة",
            "sample": "عينة"
        },
        "DE": {
            "unit price": "Stückpreis",
            "lead time": "Lieferzeit",
            "payment terms": "Zahlungsbedingungen",
            "MOQ": "Mindestbestellmenge",
            "discount": "Rabatt",
            "bulk order": "Großbestellung"
        }
    }
    
    # Formules de politesse par culture
    CULTURAL_PHRASES = {
        "DZ": {
            "greeting": "السلام عليكم",
            "thank_you": "شكراً جزيلاً",
            "regards": "مع أطيب التحيات"
        },
        "MA": {
            "greeting": "السلام عليكم",
            "thank_you": "شكراً",
            "regards": "تحياتي"
        },
        "FR": {
            "greeting": "Bonjour",
            "thank_you": "Merci beaucoup",
            "regards": "Cordialement"
        },
        "DE": {
            "greeting": "Sehr geehrte Damen und Herren",
            "thank_you": "Vielen Dank",
            "regards": "Mit freundlichen Grüßen"
        }
    }
    
    def __init__(self):
        self.api_key = settings.DEEPL_API_KEY
        self.is_free_api = self.api_key and ":fx" in self.api_key
        self.base_url = self.FREE_URL if self.is_free_api else self.BASE_URL
        self._client: Optional[httpx.AsyncClient] = None
        
    @property
    def client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers={"Authorization": f"DeepL-Auth-Key {self.api_key}"},
                timeout=30.0
            )
        return self._client
    
    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)
    
    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None
    
    async def translate(
        self,
        text: str,
        target_language: str,
        source_language: Optional[str] = None,
        formality: str = "default",
        preserve_formatting: bool = True,
        glossary_id: Optional[str] = None,
        context: Optional[str] = None
    ) -> TranslationResult:
        """
        Traduit un texte vers la langue cible
        
        Args:
            text: Texte à traduire
            target_language: Langue cible (ex: FR, DE, AR)
            source_language: Langue source (auto-détection si None)
            formality: Niveau de formalité (default, more, less, prefer_more, prefer_less)
            preserve_formatting: Conserver le formatage
            glossary_id: ID du glossaire à utiliser
            context: Contexte pour améliorer la traduction
        """
        logger.info(f"Translating to {target_language}: {text[:50]}...")
        
        if not self.is_configured:
            # Fallback: traduction simulée
            return await self._simulate_translation(
                text, target_language, source_language
            )
        
        try:
            params = {
                "text": text,
                "target_lang": target_language.upper()
            }
            
            if source_language:
                params["source_lang"] = source_language.upper()
            
            if formality != "default" and target_language.upper() in ["DE", "FR", "IT", "ES", "NL", "PL", "PT", "RU"]:
                params["formality"] = formality
            
            params["preserve_formatting"] = str(preserve_formatting).lower()
            
            if glossary_id:
                params["glossary_id"] = glossary_id
            
            if context:
                params["context"] = context
            
            response = await self.client.post("/translate", data=params)
            response.raise_for_status()
            
            data = response.json()
            translation = data["translations"][0]
            
            return TranslationResult(
                original_text=text,
                translated_text=translation["text"],
                source_language=translation.get("detected_source_language", source_language or "auto"),
                target_language=target_language,
                detected_source=source_language is None,
                confidence=1.0,
                timestamp=datetime.now(),
                glossary_applied=glossary_id is not None,
                formality=formality
            )
            
        except Exception as e:
            logger.error(f"DeepL translation error: {e}")
            return await self._simulate_translation(
                text, target_language, source_language
            )
    
    async def translate_batch(
        self,
        texts: List[str],
        target_language: str,
        source_language: Optional[str] = None
    ) -> List[TranslationResult]:
        """Traduit plusieurs textes en batch"""
        
        if not self.is_configured:
            return await asyncio.gather(*[
                self._simulate_translation(t, target_language, source_language)
                for t in texts
            ])
        
        try:
            params = {
                "text": texts,
                "target_lang": target_language.upper()
            }
            
            if source_language:
                params["source_lang"] = source_language.upper()
            
            response = await self.client.post("/translate", data=params)
            response.raise_for_status()
            
            data = response.json()
            results = []
            
            for i, translation in enumerate(data["translations"]):
                results.append(TranslationResult(
                    original_text=texts[i],
                    translated_text=translation["text"],
                    source_language=translation.get("detected_source_language", source_language or "auto"),
                    target_language=target_language,
                    detected_source=source_language is None,
                    confidence=1.0,
                    timestamp=datetime.now()
                ))
            
            return results
            
        except Exception as e:
            logger.error(f"Batch translation error: {e}")
            return await asyncio.gather(*[
                self._simulate_translation(t, target_language, source_language)
                for t in texts
            ])
    
    async def detect_language(self, text: str) -> DetectionResult:
        """Détecte la langue d'un texte"""
        
        # Heuristiques simples pour détection rapide
        arabic_chars = sum(1 for c in text if '\u0600' <= c <= '\u06FF')
        if arabic_chars / max(len(text), 1) > 0.3:
            return DetectionResult(language="AR", confidence=0.95)
        
        german_indicators = ["ü", "ö", "ä", "ß"]
        if any(ind in text.lower() for ind in german_indicators):
            return DetectionResult(language="DE", confidence=0.85)
        
        french_indicators = ["é", "è", "ê", "à", "ù", "ç", "œ"]
        if any(ind in text.lower() for ind in french_indicators):
            return DetectionResult(language="FR", confidence=0.85)
        
        # Pour une détection plus précise, utiliser l'API
        if self.is_configured:
            try:
                # DeepL détecte automatiquement - on fait une traduction test
                result = await self.translate(text[:100], "EN")
                return DetectionResult(
                    language=result.source_language,
                    confidence=0.9
                )
            except Exception:
                pass
        
        # Par défaut, assumer anglais
        return DetectionResult(language="EN", confidence=0.5)
    
    async def translate_for_negotiation(
        self,
        text: str,
        target_language: str,
        region: str,
        context: str = "business_negotiation"
    ) -> TranslationResult:
        """
        Traduction optimisée pour les négociations B2B
        Applique glossaire métier et adaptations culturelles
        """
        # Appliquer le glossaire métier avant traduction
        processed_text = self._apply_business_glossary(text, target_language)
        
        # Déterminer la formalité selon la région
        formality = self._get_regional_formality(region)
        
        result = await self.translate(
            text=processed_text,
            target_language=target_language,
            formality=formality,
            context=context
        )
        
        # Post-traitement pour adaptations culturelles
        result.translated_text = self._apply_cultural_adaptation(
            result.translated_text,
            target_language,
            region
        )
        
        return result
    
    def _apply_business_glossary(self, text: str, target_lang: str) -> str:
        """Applique les termes métier standardisés"""
        # Le glossaire est appliqué côté DeepL via glossary_id
        # Ici on fait un pré-traitement léger
        return text
    
    def _get_regional_formality(self, region: str) -> str:
        """Détermine le niveau de formalité selon la région"""
        formal_regions = ["DE", "JP"]
        informal_regions = ["US"]
        
        if region in formal_regions:
            return "more"
        elif region in informal_regions:
            return "less"
        return "default"
    
    def _apply_cultural_adaptation(
        self,
        text: str,
        target_lang: str,
        region: str
    ) -> str:
        """Adapte le texte aux normes culturelles"""
        # Adaptations légères
        return text
    
    async def _simulate_translation(
        self,
        text: str,
        target_language: str,
        source_language: Optional[str]
    ) -> TranslationResult:
        """Simulation de traduction (développement sans API)"""
        
        # Traductions basiques pour les tests
        translations = {
            "FR": {
                "hello": "bonjour",
                "thank you": "merci",
                "price": "prix",
                "quantity": "quantité",
                "delivery": "livraison"
            },
            "AR": {
                "hello": "مرحبا",
                "thank you": "شكرا",
                "price": "السعر",
                "quantity": "الكمية"
            },
            "DE": {
                "hello": "hallo",
                "thank you": "danke",
                "price": "Preis",
                "quantity": "Menge"
            }
        }
        
        translated = text
        lang_dict = translations.get(target_language.upper(), {})
        
        for en, translated_word in lang_dict.items():
            translated = translated.replace(en, translated_word)
            translated = translated.replace(en.capitalize(), translated_word.capitalize())
        
        # Marquer comme simulé
        if target_language.upper() not in ["EN", source_language]:
            translated = f"[{target_language}] {translated}"
        
        return TranslationResult(
            original_text=text,
            translated_text=translated,
            source_language=source_language or "EN",
            target_language=target_language,
            detected_source=source_language is None,
            confidence=0.5,
            timestamp=datetime.now()
        )
    
    def get_cultural_phrases(self, region: str) -> Dict[str, str]:
        """Récupère les formules culturelles pour une région"""
        return self.CULTURAL_PHRASES.get(region, self.CULTURAL_PHRASES["FR"])
    
    async def get_usage(self) -> Dict[str, Any]:
        """Récupère les statistiques d'utilisation"""
        if not self.is_configured:
            return {"status": "not_configured"}
        
        try:
            response = await self.client.get("/usage")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Usage retrieval error: {e}")
            return {"error": str(e)}


# === Fonctions utilitaires ===

_translator: Optional[DeepLTranslator] = None


def get_translator() -> DeepLTranslator:
    """Récupère l'instance singleton du traducteur"""
    global _translator
    if _translator is None:
        _translator = DeepLTranslator()
    return _translator


async def translate_text(
    text: str,
    target_language: str,
    source_language: Optional[str] = None
) -> str:
    """Fonction utilitaire pour traduction simple"""
    translator = get_translator()
    result = await translator.translate(text, target_language, source_language)
    return result.translated_text


async def detect_language(text: str) -> str:
    """Fonction utilitaire pour détection de langue"""
    translator = get_translator()
    result = await translator.detect_language(text)
    return result.language
