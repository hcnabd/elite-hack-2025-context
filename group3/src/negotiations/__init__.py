"""
===========================================
Negotiations Module - Négociation IA
===========================================
Module 5: Négociation vocale et textuelle multilingue
"""

from .voice_engine import VoiceEngine, ElevenLabsClient, RetellClient
from .strategy_generator import StrategyGenerator, NegotiationScript
from .pipeline import SmartNegotiationPipeline, NegotiationExecutor

__all__ = [
    "VoiceEngine",
    "ElevenLabsClient",
    "RetellClient",
    "StrategyGenerator",
    "NegotiationScript",
    "SmartNegotiationPipeline",
    "NegotiationExecutor"
]
