"""
Celeryタスク定義
ワークフローの非同期実行を実装
"""
from celery import Celery
from sqlalchemy.orm import Session
import os

from database import SessionLocal
from application.container import build_use_case_container

# Celeryアプリケーション
redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
celery_app = Celery("workflow_tasks", broker=redis_url, backend=redis_url)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)


@celery_app.task(name="tasks.execute_workflow_task")
def execute_workflow_task(execution_id: str):
    """
    ワークフローを実行するタスク
    """
    db: Session = SessionLocal()
    container = build_use_case_container(db)
    try:
        execution = container.process_workflow_execution.execute(execution_id)
        return {
            "status": execution.status.value,
            "output": execution.output_data,
            "error": execution.error_message,
        }
    except Exception as e:
        return {"status": "failed", "error": str(e)}

    finally:
        db.close()
