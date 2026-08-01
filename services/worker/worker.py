import sys
from pathlib import Path

from celery import Celery

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

app = Celery(
    "printguard_worker",
    broker="redis://redis:6379/0",
    backend="redis://redis:6379/0",
)

app.autodiscover_tasks(["services.worker.tasks"])
