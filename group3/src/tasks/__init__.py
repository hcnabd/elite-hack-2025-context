"""
===========================================
Tasks Module - Celery Tasks
===========================================
Tâches asynchrones pour sourcing et négociations
"""

from .celery_app import celery_app, get_task_info, revoke_task
from .negotiation_tasks import (
    initiate_voice_negotiation,
    conduct_text_negotiation,
    send_rfq_batch,
    process_supplier_vetting
)
from .sourcing_tasks import (
    search_suppliers_async,
    verify_supplier_async,
    check_authorization_status
)

__all__ = [
    "celery_app",
    "get_task_info",
    "revoke_task",
    "initiate_voice_negotiation",
    "conduct_text_negotiation",
    "send_rfq_batch",
    "process_supplier_vetting",
    "search_suppliers_async",
    "verify_supplier_async",
    "check_authorization_status"
]
