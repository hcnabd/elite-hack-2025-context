"""
===========================================
Voice Engine - Moteur Vocal IA 2025
===========================================
Intégration ElevenLabs V3 + Retell AI pour
négociations vocales à faible latence
"""

import asyncio
import base64
from datetime import datetime
from typing import Dict, List, Optional, Any, AsyncGenerator
from enum import Enum
import httpx
from loguru import logger
from pydantic import BaseModel, Field

from ..config import settings


class VoiceEmotion(str, Enum):
    """Émotions vocales supportées (ElevenLabs V3)"""
    NEUTRAL = "neutral"
    CONFIDENT = "confident"
    FRIENDLY = "friendly"
    PROFESSIONAL = "professional"
    EMPATHETIC = "empathetic"
    ASSERTIVE = "assertive"


class VoicePacing(str, Enum):
    """Rythme de parole"""
    SLOW = "slow"
    NORMAL = "normal"
    DELIBERATE = "deliberate"
    FAST = "fast"


class VoiceConfig(BaseModel):
    """Configuration vocale"""
    voice_id: str = "bella"
    language: str = "fr-FR"
    emotion: VoiceEmotion = VoiceEmotion.PROFESSIONAL
    pacing: VoicePacing = VoicePacing.DELIBERATE
    stability: float = Field(default=0.75, ge=0, le=1)
    similarity_boost: float = Field(default=0.75, ge=0, le=1)
    style: float = Field(default=0.5, ge=0, le=1)


class AudioResult(BaseModel):
    """Résultat audio"""
    audio_data: Optional[bytes] = None
    audio_url: Optional[str] = None
    duration_seconds: float = 0.0
    format: str = "mp3"
    sample_rate: int = 44100
    generated_at: datetime = Field(default_factory=datetime.now)
    latency_ms: float = 0.0


class TranscriptionResult(BaseModel):
    """Résultat de transcription"""
    text: str
    language: str
    confidence: float = Field(ge=0, le=1)
    words: List[Dict[str, Any]] = Field(default_factory=list)
    duration_seconds: float = 0.0


class ElevenLabsClient:
    """
    Client ElevenLabs V3 (2025)
    - Support multilingue (MENA/Afrique)
    - Contrôle émotionnel avancé
    - Clonage de voix
    """
    
    BASE_URL = "https://api.elevenlabs.io/v1"
    
    # Voix optimisées pour négociation B2B
    NEGOTIATION_VOICES = {
        "fr-FR": "bella",  # Française professionnelle
        "ar-DZ": "adam",   # Arabe MENA
        "ar-MA": "adam",
        "en-GB": "james",  # Anglais business
        "de-DE": "hannah", # Allemand
    }
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.ELEVENLABS_API_KEY
        self._client: Optional[httpx.AsyncClient] = None
    
    @property
    def is_configured(self) -> bool:
        return self.api_key is not None
    
    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                headers={
                    "xi-api-key": self.api_key,
                    "Content-Type": "application/json"
                },
                timeout=60.0
            )
        return self._client
    
    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()
    
    async def text_to_speech(
        self,
        text: str,
        config: Optional[VoiceConfig] = None
    ) -> AudioResult:
        """
        Convertit du texte en parole avec contrôle émotionnel
        """
        start_time = datetime.now()
        config = config or VoiceConfig()
        
        if not self.is_configured:
            return await self._mock_tts(text, config)
        
        try:
            client = await self._get_client()
            
            voice_id = self.NEGOTIATION_VOICES.get(
                config.language, 
                config.voice_id
            )
            
            payload = {
                "text": text,
                "model_id": "eleven_multilingual_v2",
                "voice_settings": {
                    "stability": config.stability,
                    "similarity_boost": config.similarity_boost,
                    "style": config.style,
                    "use_speaker_boost": True
                }
            }
            
            # Ajout contrôle émotionnel V3
            if config.emotion != VoiceEmotion.NEUTRAL:
                payload["voice_settings"]["emotion"] = config.emotion.value
            
            response = await client.post(
                f"{self.BASE_URL}/text-to-speech/{voice_id}",
                json=payload
            )
            response.raise_for_status()
            
            audio_data = response.content
            latency = (datetime.now() - start_time).total_seconds() * 1000
            
            # Estimation durée (en production: analyse audio réelle)
            duration = len(text) / 15  # ~15 chars/sec
            
            return AudioResult(
                audio_data=audio_data,
                duration_seconds=duration,
                format="mp3",
                latency_ms=latency
            )
            
        except Exception as e:
            logger.error(f"ElevenLabs TTS error: {e}")
            return await self._mock_tts(text, config)
    
    async def text_to_speech_stream(
        self,
        text: str,
        config: Optional[VoiceConfig] = None
    ) -> AsyncGenerator[bytes, None]:
        """
        Streaming TTS pour faible latence
        """
        config = config or VoiceConfig()
        
        if not self.is_configured:
            yield b"mock_audio_stream"
            return
        
        try:
            client = await self._get_client()
            voice_id = self.NEGOTIATION_VOICES.get(
                config.language, 
                config.voice_id
            )
            
            async with client.stream(
                "POST",
                f"{self.BASE_URL}/text-to-speech/{voice_id}/stream",
                json={
                    "text": text,
                    "model_id": "eleven_multilingual_v2",
                    "voice_settings": {
                        "stability": config.stability,
                        "similarity_boost": config.similarity_boost
                    }
                }
            ) as response:
                async for chunk in response.aiter_bytes():
                    yield chunk
                    
        except Exception as e:
            logger.error(f"ElevenLabs streaming error: {e}")
            yield b""
    
    async def get_voices(self) -> List[Dict[str, Any]]:
        """Récupère les voix disponibles"""
        if not self.is_configured:
            return [
                {"voice_id": "bella", "name": "Bella", "language": "fr-FR"},
                {"voice_id": "adam", "name": "Adam", "language": "ar"},
                {"voice_id": "james", "name": "James", "language": "en-GB"},
            ]
        
        try:
            client = await self._get_client()
            response = await client.get(f"{self.BASE_URL}/voices")
            response.raise_for_status()
            return response.json().get("voices", [])
        except Exception as e:
            logger.error(f"Get voices error: {e}")
            return []
    
    async def _mock_tts(
        self, 
        text: str, 
        config: VoiceConfig
    ) -> AudioResult:
        """TTS simulé pour développement"""
        await asyncio.sleep(0.2)  # Simuler latence
        
        # Générer un fichier audio mock (silence)
        mock_audio = b"\x00" * 1000
        
        return AudioResult(
            audio_data=mock_audio,
            duration_seconds=len(text) / 15,
            format="mp3",
            latency_ms=200,
            sample_rate=44100
        )


class RetellClient:
    """
    Client Retell AI pour conversations vocales temps réel
    - Latence ultra-faible (<300ms)
    - Gestion des interruptions
    - Annulation de bruit
    """
    
    BASE_URL = "https://api.retellai.com"
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.RETELL_API_KEY
        self.agent_id = settings.RETELL_AGENT_ID
        self._client: Optional[httpx.AsyncClient] = None
    
    @property
    def is_configured(self) -> bool:
        return self.api_key is not None
    
    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                timeout=30.0
            )
        return self._client
    
    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()
    
    async def create_call(
        self,
        phone_number: str,
        agent_prompt: str,
        language: str = "fr-FR",
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Crée un appel vocal avec agent IA
        """
        if not self.is_configured:
            return self._mock_create_call(phone_number)
        
        try:
            client = await self._get_client()
            
            payload = {
                "agent_id": self.agent_id,
                "phone_number": phone_number,
                "agent_prompt": agent_prompt,
                "language": language,
                "low_latency": True,
                "background_noise_cancel": True,
                "metadata": metadata or {}
            }
            
            response = await client.post(
                f"{self.BASE_URL}/calls",
                json=payload
            )
            response.raise_for_status()
            
            return response.json()
            
        except Exception as e:
            logger.error(f"Retell create call error: {e}")
            return self._mock_create_call(phone_number)
    
    async def get_call_status(self, call_id: str) -> Dict[str, Any]:
        """Récupère le statut d'un appel"""
        if not self.is_configured:
            return {"call_id": call_id, "status": "simulation"}
        
        try:
            client = await self._get_client()
            response = await client.get(f"{self.BASE_URL}/calls/{call_id}")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Get call status error: {e}")
            return {"call_id": call_id, "status": "error", "error": str(e)}
    
    async def end_call(self, call_id: str) -> Dict[str, Any]:
        """Termine un appel"""
        if not self.is_configured:
            return {"call_id": call_id, "status": "ended"}
        
        try:
            client = await self._get_client()
            response = await client.post(f"{self.BASE_URL}/calls/{call_id}/end")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"End call error: {e}")
            return {"call_id": call_id, "status": "error"}
    
    async def get_transcript(self, call_id: str) -> TranscriptionResult:
        """Récupère la transcription d'un appel"""
        if not self.is_configured:
            return TranscriptionResult(
                text="[Transcription simulée]",
                language="fr-FR",
                confidence=0.95
            )
        
        try:
            client = await self._get_client()
            response = await client.get(
                f"{self.BASE_URL}/calls/{call_id}/transcript"
            )
            response.raise_for_status()
            data = response.json()
            
            return TranscriptionResult(
                text=data.get("text", ""),
                language=data.get("language", "fr-FR"),
                confidence=data.get("confidence", 0.9),
                words=data.get("words", []),
                duration_seconds=data.get("duration", 0)
            )
        except Exception as e:
            logger.error(f"Get transcript error: {e}")
            return TranscriptionResult(text="", language="fr-FR", confidence=0)
    
    def _mock_create_call(self, phone_number: str) -> Dict[str, Any]:
        """Mock création d'appel"""
        return {
            "call_id": f"call_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "phone_number": phone_number,
            "status": "simulation",
            "agent_id": self.agent_id or "mock_agent",
            "websocket_url": "wss://mock.retellai.com/ws"
        }


class TwilioVoiceClient:
    """
    Client Twilio pour les appels téléphoniques
    Intégré avec Retell AI pour l'intelligence vocale
    """
    
    def __init__(self):
        self.account_sid = settings.TWILIO_ACCOUNT_SID
        self.auth_token = settings.TWILIO_AUTH_TOKEN
        self.phone_number = settings.TWILIO_PHONE_NUMBER
        self._client = None
    
    @property
    def is_configured(self) -> bool:
        return all([self.account_sid, self.auth_token, self.phone_number])
    
    async def make_call(
        self,
        to_number: str,
        twiml: str
    ) -> Dict[str, Any]:
        """Initie un appel Twilio"""
        if not self.is_configured:
            return self._mock_call(to_number)
        
        try:
            # Import Twilio synchrone - utilisé en mode async-safe
            from twilio.rest import Client
            
            client = Client(self.account_sid, self.auth_token)
            
            call = client.calls.create(
                to=to_number,
                from_=self.phone_number,
                twiml=twiml
            )
            
            return {
                "call_sid": call.sid,
                "status": call.status,
                "to": to_number,
                "from": self.phone_number
            }
            
        except Exception as e:
            logger.error(f"Twilio call error: {e}")
            return self._mock_call(to_number)
    
    def _mock_call(self, to_number: str) -> Dict[str, Any]:
        """Mock appel Twilio"""
        return {
            "call_sid": f"CA{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "status": "simulation",
            "to": to_number,
            "from": self.phone_number or "+33000000000"
        }


class VoiceEngine:
    """
    Moteur vocal unifié pour négociations
    Combine ElevenLabs (TTS) + Retell (agent) + Twilio (téléphonie)
    """
    
    def __init__(self):
        self.elevenlabs = ElevenLabsClient()
        self.retell = RetellClient()
        self.twilio = TwilioVoiceClient()
    
    @property
    def is_fully_configured(self) -> bool:
        return all([
            self.elevenlabs.is_configured,
            self.retell.is_configured,
            self.twilio.is_configured
        ])
    
    async def synthesize_negotiation_speech(
        self,
        text: str,
        language: str = "fr-FR",
        emotion: VoiceEmotion = VoiceEmotion.CONFIDENT,
        pacing: VoicePacing = VoicePacing.DELIBERATE
    ) -> AudioResult:
        """
        Synthétise un message de négociation avec ton approprié
        """
        config = VoiceConfig(
            language=language,
            emotion=emotion,
            pacing=pacing,
            stability=0.8,  # Voix stable pour négociation
            similarity_boost=0.7
        )
        
        return await self.elevenlabs.text_to_speech(text, config)
    
    async def initiate_voice_negotiation(
        self,
        phone_number: str,
        negotiation_script: str,
        language: str = "fr-FR",
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Lance une négociation vocale complète
        """
        logger.info(f"Initiating voice negotiation to {phone_number}")
        
        # Créer l'appel avec Retell AI
        call_result = await self.retell.create_call(
            phone_number=phone_number,
            agent_prompt=negotiation_script,
            language=language,
            metadata=context
        )
        
        return {
            "call_id": call_result.get("call_id"),
            "status": "initiated",
            "phone_number": phone_number,
            "language": language,
            "websocket_url": call_result.get("websocket_url"),
            "initiated_at": datetime.now().isoformat()
        }
    
    async def get_negotiation_transcript(
        self,
        call_id: str
    ) -> TranscriptionResult:
        """
        Récupère la transcription d'une négociation vocale
        """
        return await self.retell.get_transcript(call_id)
    
    async def health_check(self) -> Dict[str, Any]:
        """Vérifie l'état des services vocaux"""
        return {
            "elevenlabs": {
                "configured": self.elevenlabs.is_configured,
                "status": "ok" if self.elevenlabs.is_configured else "not_configured"
            },
            "retell": {
                "configured": self.retell.is_configured,
                "status": "ok" if self.retell.is_configured else "not_configured"
            },
            "twilio": {
                "configured": self.twilio.is_configured,
                "status": "ok" if self.twilio.is_configured else "not_configured"
            },
            "fully_operational": self.is_fully_configured
        }
    
    async def close(self):
        """Ferme les connexions"""
        await self.elevenlabs.close()
        await self.retell.close()
