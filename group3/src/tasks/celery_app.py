"""
===========================================
Celery App - Configuration Celery
===========================================
Configuration centrale de Celery avec Redis
"""

import os
from celery import Celery
from kombu import Queue, Exchange
from loguru import logger

from ..config import settings


# Configuration Celery
celery_app = Celery(
    "sourcing_negotiations",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "src.tasks.negotiation_tasks",
        "src.tasks.sourcing_tasks"
    ]
)

# Configuration avancée
celery_app.conf.update(
    # Sérialisation
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    
    # Timezone
    timezone="Europe/Paris",
    enable_utc=True,
    
    # Task settings
    task_track_started=True,
    task_time_limit=3600,  # 1 heure max par tâche
    task_soft_time_limit=3300,  # Warning à 55 min
    
    # Result settings
    result_expires=86400,  # Résultats expirés après 24h
    
    # Worker settings
    worker_prefetch_multiplier=1,
    worker_concurrency=4,
    
    # Retry settings
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    
    # Rate limiting
    task_default_rate_limit="100/m",
    
    # Queues
    task_queues=(
        Queue("default", Exchange("default"), routing_key="default"),
        Queue("negotiations", Exchange("negotiations"), routing_key="negotiations.#"),
        Queue("sourcing", Exchange("sourcing"), routing_key="sourcing.#"),
        Queue("voice", Exchange("voice"), routing_key="voice.#"),
    ),
    
    # Default queue
    task_default_queue="default",
    task_default_exchange="default",
    task_default_routing_key="default",
    
    # Routes
    task_routes={
        "src.tasks.negotiation_tasks.*": {"queue": "negotiations"},
        "src.tasks.sourcing_tasks.*": {"queue": "sourcing"},
        "*voice*": {"queue": "voice"},
    },
    
    # Beat schedule (tâches périodiques)
    beat_schedule={
        "check-pending-authorizations": {
            "task": "src.tasks.sourcing_tasks.check_authorization_status",
            "schedule": 3600.0,  # Toutes les heures
        },
        "cleanup-expired-results": {
            "task": "src.tasks.sourcing_tasks.cleanup_expired_results",
            "schedule": 86400.0,  # Tous les jours
        },
    },
)


# Signaux
@celery_app.on_after_configure.connect
def setup_periodic_tasks(sender, **kwargs):
    """Configure les tâches périodiques"""
    logger.info("Celery periodic tasks configured")


@celery_app.task(bind=True)
def debug_task(self):
    """Tâche de debug"""
    logger.info(f"Debug task: Request: {self.request!r}")
    return {"status": "ok", "worker": self.request.hostname}


def get_task_info(task_id: str) -> dict:
    """Récupère les informations d'une tâche"""
    result = celery_app.AsyncResult(task_id)
    
    return {
        "task_id": task_id,
        "status": result.status,
        "ready": result.ready(),
        "successful": result.successful() if result.ready() else None,
        "result": result.result if result.ready() else None,
        "traceback": str(result.traceback) if result.failed() else None,
    }


def revoke_task(task_id: str, terminate: bool = False) -> bool:
    """Révoque une tâche"""
    try:
        celery_app.control.revoke(task_id, terminate=terminate)
        logger.info(f"Task {task_id} revoked")
        return True
    except Exception as e:
        logger.error(f"Failed to revoke task {task_id}: {e}")
        return False


# Contexte async pour les tâches
class AsyncTaskContext:
    """Contexte pour exécuter du code async dans les tâches Celery"""
    
    def __init__(self):
        self._loop = None
    
    def get_loop(self):
        import asyncio
        if self._loop is None or self._loop.is_closed():
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)
        return self._loop
    
    def run(self, coro):
        """Exécute une coroutine dans le loop"""
        loop = self.get_loop()
        return loop.run_until_complete(coro)
    
    def cleanup(self):
        """Nettoie le loop"""
        if self._loop and not self._loop.is_closed():
            self._loop.close()
            self._loop = None


async_context = AsyncTaskContext()
