import structlog
import logging
from datetime import datetime, timezone


def setup_logging():
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.dev.ConsoleRenderer()
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str = None):
    return structlog.get_logger(name or __name__)


class AutomationLogger:
    def __init__(self, workflow_id: str, run_id: str):
        self.workflow_id = workflow_id
        self.run_id = run_id
        self.logger = get_logger(f"workflow.{workflow_id}")

    def log_step(self, step: str, status: str, data: dict = None, error: str = None):
        self.logger.info(
            "workflow_step",
            workflow_id=self.workflow_id,
            run_id=self.run_id,
            step=step,
            status=status,
            data=data,
            error=error,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

    def log_error(self, step: str, error: str, data: dict = None):
        self.logger.error(
            "workflow_error",
            workflow_id=self.workflow_id,
            run_id=self.run_id,
            step=step,
            error=error,
            data=data,
        )

    def log_completion(self, result: dict, duration_ms: int):
        self.logger.info(
            "workflow_completed",
            workflow_id=self.workflow_id,
            run_id=self.run_id,
            duration_ms=duration_ms,
            result=result,
        )
