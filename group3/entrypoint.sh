#!/bin/bash
set -e

if [ "$1" = "worker" ]; then
    echo "Starting Celery Worker..."
    exec celery -A src.tasks.celery_app worker --loglevel=${LOG_LEVEL:-INFO} -Q default,negotiations,sourcing,voice
elif [ "$1" = "beat" ]; then
    echo "Starting Celery Beat..."
    exec celery -A src.tasks.celery_app beat --loglevel=${LOG_LEVEL:-INFO}
elif [ "$1" = "flower" ]; then
    echo "Starting Flower monitoring..."
    exec celery -A src.tasks.celery_app flower --port=5555
else
    echo "Starting FastAPI application..."
    exec uvicorn src.app:app --host ${HOST:-0.0.0.0} --port ${PORT:-8003}
fi
