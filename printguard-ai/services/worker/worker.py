from celery import Celery

app = Celery(
    "printguard_worker",
    broker="redis://redis:6379/0",
    backend="redis://redis:6379/0",
)

app.autodiscover_tasks(["printguard-ai.services.worker.tasks"])
