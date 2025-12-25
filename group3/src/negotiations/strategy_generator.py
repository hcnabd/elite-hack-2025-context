"""
===========================================
Strategy Generator - Génération de Stratégies
===========================================
Utilise Claude 3.5 Sonnet pour générer des
stratégies de négociation adaptées culturellement
"""

import asyncio
from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum
import httpx
from loguru import logger
from pydantic import BaseModel, Field

from ..config import settings, RegionConfig
from ..models.negotiation import (
    NegotiationRequest,
    NegotiationStrategy,
    NegotiationContext,
    NegotiationLanguage
)


class NegotiationPhase(str, Enum):
    """Phases de négociation"""
    OPENING = "opening"
    EXPLORATION = "exploration"
    BARGAINING = "bargaining"
    CLOSING = "closing"
    FOLLOW_UP = "follow_up"


class NegotiationScript(BaseModel):
    """Script de négociation généré"""
    negotiation_id: Optional[str] = None
    language: str = "fr-FR"
    
    # Scripts par phase
    opening_script: str
    exploration_points: List[str] = Field(default_factory=list)
    value_propositions: List[str] = Field(default_factory=list)
    concession_strategy: List[Dict[str, Any]] = Field(default_factory=list)
    closing_scripts: Dict[str, str] = Field(default_factory=dict)
    
    # Réponses aux objections
    objection_handlers: Dict[str, str] = Field(default_factory=dict)
    
    # Adaptation culturelle
    cultural_tips: List[str] = Field(default_factory=list)
    phrases_to_avoid: List[str] = Field(default_factory=list)
    relationship_building: List[str] = Field(default_factory=list)
    
    # Métadonnées
    generated_at: datetime = Field(default_factory=datetime.now)
    strategy_used: NegotiationStrategy = NegotiationStrategy.WIN_WIN
    confidence_score: float = Field(default=0.8, ge=0, le=1)


class CulturalProfile(BaseModel):
    """Profil culturel pour adaptation"""
    country_code: str
    negotiation_style: str
    communication_preferences: List[str] = Field(default_factory=list)
    relationship_importance: str = "high"  # low, medium, high
    time_orientation: str = "flexible"  # strict, moderate, flexible
    decision_making: str = "hierarchical"  # individual, consensus, hierarchical
    tips: List[str] = Field(default_factory=list)


class ClaudeClient:
    """
    Client Claude 3.5 Sonnet (Anthropic)
    Pour génération de stratégies de négociation
    """
    
    BASE_URL = "https://api.anthropic.com/v1"
    MODEL = "claude-3-5-sonnet-20241022"
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.ANTHROPIC_API_KEY
        self._client: Optional[httpx.AsyncClient] = None
    
    @property
    def is_configured(self) -> bool:
        return self.api_key is not None
    
    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                headers={
                    "x-api-key": self.api_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json"
                },
                timeout=60.0
            )
        return self._client
    
    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()
    
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 2000,
        temperature: float = 0.7
    ) -> str:
        """Génère du texte avec Claude"""
        if not self.is_configured:
            return await self._mock_generate(prompt)
        
        try:
            client = await self._get_client()
            
            messages = [{"role": "user", "content": prompt}]
            
            payload = {
                "model": self.MODEL,
                "max_tokens": max_tokens,
                "temperature": temperature,
                "messages": messages
            }
            
            if system_prompt:
                payload["system"] = system_prompt
            
            response = await client.post(
                f"{self.BASE_URL}/messages",
                json=payload
            )
            response.raise_for_status()
            
            data = response.json()
            return data["content"][0]["text"]
            
        except Exception as e:
            logger.error(f"Claude generation error: {e}")
            return await self._mock_generate(prompt)
    
    async def _mock_generate(self, prompt: str) -> str:
        """Génération simulée"""
        await asyncio.sleep(0.3)
        return "[Réponse simulée - Claude API non configurée]"


class OpenAIClient:
    """
    Client OpenAI (GPT-4) comme fallback
    """
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.OPENAI_API_KEY
        self._client: Optional[httpx.AsyncClient] = None
    
    @property
    def is_configured(self) -> bool:
        return self.api_key is not None
    
    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url="https://api.openai.com/v1",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                timeout=60.0
            )
        return self._client
    
    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()
    
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 2000,
        temperature: float = 0.7
    ) -> str:
        """Génère du texte avec GPT-4"""
        if not self.is_configured:
            return "[OpenAI API non configurée]"
        
        try:
            client = await self._get_client()
            
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            
            response = await client.post(
                "/chat/completions",
                json={
                    "model": "gpt-4-turbo-preview",
                    "messages": messages,
                    "max_tokens": max_tokens,
                    "temperature": temperature
                }
            )
            response.raise_for_status()
            
            return response.json()["choices"][0]["message"]["content"]
            
        except Exception as e:
            logger.error(f"OpenAI generation error: {e}")
            return "[Erreur génération OpenAI]"


class StrategyGenerator:
    """
    Générateur de stratégies de négociation
    Utilise Claude 3.5 Sonnet avec fallback OpenAI
    """
    
    # Profils culturels par région
    CULTURAL_PROFILES = {
        "DZ": CulturalProfile(
            country_code="DZ",
            negotiation_style="relationship-oriented",
            communication_preferences=[
                "Personal greetings important",
                "Hospitality gestures valued",
                "Patience in negotiations"
            ],
            relationship_importance="high",
            time_orientation="flexible",
            decision_making="hierarchical",
            tips=[
                "Begin with personal questions and rapport building",
                "Tea/coffee offering is customary",
                "Avoid rushing to business topics",
                "Respect for seniority is important",
                "Family and health inquiries appreciated"
            ]
        ),
        "MA": CulturalProfile(
            country_code="MA",
            negotiation_style="relationship-oriented",
            communication_preferences=[
                "Formal greetings",
                "Respect for hierarchy",
                "Indirect communication style"
            ],
            relationship_importance="high",
            time_orientation="moderate",
            decision_making="hierarchical",
            tips=[
                "Use formal titles",
                "Build trust before discussing price",
                "Be patient with decision timeline"
            ]
        ),
        "FR": CulturalProfile(
            country_code="FR",
            negotiation_style="analytical",
            communication_preferences=[
                "Logical argumentation",
                "Formal business style",
                "Written confirmations important"
            ],
            relationship_importance="medium",
            time_orientation="moderate",
            decision_making="consensus",
            tips=[
                "Prepare detailed documentation",
                "Use formal vous/vous",
                "Lunch meetings common"
            ]
        ),
        "DE": CulturalProfile(
            country_code="DE",
            negotiation_style="direct",
            communication_preferences=[
                "Punctuality essential",
                "Facts and figures",
                "Clear agenda"
            ],
            relationship_importance="medium",
            time_orientation="strict",
            decision_making="consensus",
            tips=[
                "Be punctual",
                "Have all technical details ready",
                "Direct communication appreciated"
            ]
        )
    }
    
    SYSTEM_PROMPT = """Tu es un expert en négociation B2B internationale, spécialisé dans 
le commerce avec les pays MENA (Algérie, Maroc, Tunisie) et l'Europe.

Tu génères des stratégies de négociation adaptées culturellement pour l'achat de:
- Matières premières industrielles (polymères, résines, verre)
- Équipements industriels 5.0
- Composants et machines

Tes stratégies doivent:
1. Être adaptées au contexte culturel du fournisseur
2. Inclure des scripts en français et/ou arabe selon le pays
3. Proposer des techniques de négociation win-win
4. Tenir compte des spécificités du commerce B2B industriel
5. Inclure des réponses aux objections courantes

Format de réponse: JSON structuré."""
    
    def __init__(self):
        self.claude = ClaudeClient()
        self.openai = OpenAIClient()
    
    async def generate_strategy(
        self,
        request: NegotiationRequest
    ) -> NegotiationScript:
        """
        Génère une stratégie de négociation complète
        """
        logger.info(
            f"Generating strategy for {request.supplier_name} "
            f"({request.context.country})"
        )
        
        # Récupérer le profil culturel
        cultural_profile = self.CULTURAL_PROFILES.get(
            request.context.country,
            self.CULTURAL_PROFILES["FR"]  # Default
        )
        
        # Construire le prompt
        prompt = self._build_strategy_prompt(request, cultural_profile)
        
        # Générer avec Claude (ou fallback OpenAI)
        if self.claude.is_configured:
            response = await self.claude.generate(
                prompt=prompt,
                system_prompt=self.SYSTEM_PROMPT,
                temperature=0.7
            )
        elif self.openai.is_configured:
            response = await self.openai.generate(
                prompt=prompt,
                system_prompt=self.SYSTEM_PROMPT,
                temperature=0.7
            )
        else:
            # Générer un script par défaut
            return self._generate_default_script(request, cultural_profile)
        
        # Parser la réponse
        return self._parse_strategy_response(response, request, cultural_profile)
    
    async def generate_response(
        self,
        negotiation_context: Dict[str, Any],
        last_message: str,
        phase: NegotiationPhase = NegotiationPhase.BARGAINING
    ) -> str:
        """
        Génère une réponse contextuelle pendant la négociation
        """
        prompt = f"""
Contexte de négociation:
- Produit: {negotiation_context.get('product_name')}
- Prix cible: {negotiation_context.get('target_price')}€
- Prix actuel discuté: {negotiation_context.get('current_price')}€
- Phase: {phase.value}

Dernier message du fournisseur:
"{last_message}"

Génère une réponse de négociation professionnelle et persuasive.
La réponse doit être directe, sans préfixe ni explication.
"""
        
        if self.claude.is_configured:
            return await self.claude.generate(prompt, max_tokens=500)
        elif self.openai.is_configured:
            return await self.openai.generate(prompt, max_tokens=500)
        else:
            return self._generate_default_response(phase)
    
    def _build_strategy_prompt(
        self,
        request: NegotiationRequest,
        profile: CulturalProfile
    ) -> str:
        """Construit le prompt pour la génération de stratégie"""
        
        return f"""
Génère une stratégie de négociation complète pour ce contexte:

## Informations Fournisseur
- Nom: {request.supplier_name}
- Pays: {request.context.country}
- Langue préférée: {request.context.language.value}

## Produit
- Nom: {request.product_name}
- Catégorie: {request.product_category}

## Objectifs de Prix
- Prix initial fournisseur: {request.terms.initial_price}€
- Notre prix cible: {request.terms.target_price}€
- Prix minimum acceptable: {request.terms.min_acceptable_price}€
- Quantité: {request.terms.quantity} {request.terms.unit}

## Stratégie Demandée
- Style: {request.strategy.value}
- Rounds max: {request.max_rounds}

## Profil Culturel ({profile.country_code})
- Style de négociation: {profile.negotiation_style}
- Importance des relations: {profile.relationship_importance}
- Orientation temps: {profile.time_orientation}
- Conseils: {', '.join(profile.tips[:3])}

Génère un JSON avec:
1. opening_script: Message d'ouverture adapté culturellement
2. exploration_points: 5 points à explorer
3. value_propositions: 3 propositions de valeur
4. concession_strategy: 3 niveaux de concession avec conditions
5. closing_scripts: Scripts de clôture (acceptation/refus)
6. objection_handlers: 5 réponses aux objections courantes
7. cultural_tips: 5 conseils culturels spécifiques
"""
    
    def _parse_strategy_response(
        self,
        response: str,
        request: NegotiationRequest,
        profile: CulturalProfile
    ) -> NegotiationScript:
        """Parse la réponse LLM en NegotiationScript"""
        
        import json
        import re
        
        try:
            # Extraire le JSON de la réponse
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                data = json.loads(json_match.group())
                
                return NegotiationScript(
                    negotiation_id=request.negotiation_id,
                    language=request.context.language.value,
                    opening_script=data.get("opening_script", ""),
                    exploration_points=data.get("exploration_points", []),
                    value_propositions=data.get("value_propositions", []),
                    concession_strategy=data.get("concession_strategy", []),
                    closing_scripts=data.get("closing_scripts", {}),
                    objection_handlers=data.get("objection_handlers", {}),
                    cultural_tips=data.get("cultural_tips", profile.tips),
                    strategy_used=request.strategy,
                    confidence_score=0.85
                )
        except Exception as e:
            logger.warning(f"Failed to parse LLM response: {e}")
        
        # Fallback: script par défaut
        return self._generate_default_script(request, profile)
    
    def _generate_default_script(
        self,
        request: NegotiationRequest,
        profile: CulturalProfile
    ) -> NegotiationScript:
        """Génère un script par défaut sans LLM"""
        
        # Adapter selon la langue
        lang = request.context.language.value
        
        if "ar" in lang:
            opening = f"""السلام عليكم،

نحن مهتمون بشراء {request.terms.quantity} وحدة من {request.product_name}.

نود مناقشة شروط التعاون معكم.

مع خالص التحية"""
        else:
            opening = f"""Bonjour,

Nous sommes intéressés par l'achat de {request.terms.quantity} unités de {request.product_name}.

Compte tenu de notre volume et de notre intention d'établir un partenariat à long terme, nous souhaiterions discuter des conditions commerciales.

Cordialement,
Service Achats"""
        
        return NegotiationScript(
            negotiation_id=request.negotiation_id,
            language=lang,
            opening_script=opening,
            exploration_points=[
                "Capacité de production actuelle",
                "Délais de livraison standards",
                "Conditions de paiement flexibles",
                "Remises volume",
                "Garantie et SAV"
            ],
            value_propositions=[
                "Partenariat long terme avec volumes réguliers",
                "Paiement anticipé possible contre remise",
                "Référencement exclusif sur notre marché"
            ],
            concession_strategy=[
                {
                    "level": 1,
                    "price": request.terms.initial_price * 0.95,
                    "condition": "Livraison express incluse"
                },
                {
                    "level": 2,
                    "price": request.terms.initial_price * 0.90,
                    "condition": "Engagement volume annuel"
                },
                {
                    "level": 3,
                    "price": request.terms.target_price,
                    "condition": "Contrat 2 ans + paiement anticipé"
                }
            ],
            closing_scripts={
                "accept": "Nous acceptons ces conditions. Préparons le contrat.",
                "reject": "Ces conditions ne correspondent pas à notre budget. Nous reviendrons vers vous."
            },
            objection_handlers={
                "prix_trop_bas": "Nous comprenons vos contraintes. Quels volumes vous permettraient d'atteindre ce prix?",
                "delai_long": "Nous pouvons être flexibles sur la date si le prix est ajusté.",
                "quantite_insuffisante": "Nous pouvons nous engager sur des volumes plus importants sur 12 mois."
            },
            cultural_tips=profile.tips,
            strategy_used=request.strategy,
            confidence_score=0.7
        )
    
    def _generate_default_response(self, phase: NegotiationPhase) -> str:
        """Génère une réponse par défaut"""
        responses = {
            NegotiationPhase.OPENING: "Merci pour votre réponse. Nous aimerions en savoir plus sur vos conditions.",
            NegotiationPhase.EXPLORATION: "Pouvez-vous nous détailler vos capacités de production?",
            NegotiationPhase.BARGAINING: "Nous apprécions votre flexibilité. Voici notre contre-proposition...",
            NegotiationPhase.CLOSING: "Ces conditions nous conviennent. Pouvons-nous finaliser?",
            NegotiationPhase.FOLLOW_UP: "Merci pour notre échange. Nous vous recontacterons rapidement."
        }
        return responses.get(phase, "Continuons notre discussion.")
    
    async def close(self):
        """Ferme les connexions"""
        await self.claude.close()
        await self.openai.close()
