"""
Package video - Module 2
Production vidéo industrielle avec IA
"""
from video.producer import (
    VideoProducer,
    RunwayMLClient,
    PikaLabsClient,
    LocalVideoProducer,
    VideoProvider,
    get_video_producer
)

__all__ = [
    "VideoProducer",
    "RunwayMLClient",
    "PikaLabsClient",
    "LocalVideoProducer",
    "VideoProvider",
    "get_video_producer",
]
