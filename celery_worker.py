import os
from celery import Celery
from database import DATABASE_URL

# Setup Celery. If Redis is not available, we use SQLAlchemy database URL
# as the broker and result backend (using sqla/db prefix), which is supported
# by Celery out of the box and runs completely standalone!
broker_url = os.getenv("CELERY_BROKER_URL")
result_backend = os.getenv("CELERY_RESULT_BACKEND")

if not broker_url:
    # Fallback: Use a local SQLite file for Celery transport
    # This prevents the app from failing if Redis is not installed.
    db_dir = os.path.dirname(os.path.abspath(__file__))
    broker_url = f"sqla+sqlite:///{os.path.join(db_dir, 'celery_broker.db')}"

if not result_backend:
    db_dir = os.path.dirname(os.path.abspath(__file__))
    result_backend = f"db+sqlite:///{os.path.join(db_dir, 'celery_results.db')}"

celery_app = Celery(
    "whitespace_tasks",
    broker=broker_url,
    backend=result_backend
)

# Celery Configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
)

@celery_app.task
def test_background_job(name: str):
    """
    A sample background task to verify Celery infrastructure is functioning.
    """
    print(f"Executing background job for category: {name}")
    return {"status": "success", "message": f"Successfully processed {name}"}
