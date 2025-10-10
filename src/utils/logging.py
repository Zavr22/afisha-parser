"""Enhanced logging utilities with structured logging support."""

import logging
import logging.handlers
import sys
from pathlib import Path
from typing import Optional, Dict, Any
import structlog
from rich.logging import RichHandler
from rich.console import Console

from ..config import config


def setup_logging(
    level: Optional[str] = None,
    json_logs: Optional[bool] = None,
    log_file: Optional[Path] = None
) -> None:
    """Configures the logging for the entire application.

    This function sets up `structlog` for structured logging, with options
    for both human-readable console output (using `rich`) and JSON-formatted
    file output. It also configures standard logging handlers, including
    a rotating file handler.

    Args:
        level: The minimum log level to capture (e.g., 'INFO', 'DEBUG').
               If None, the value from the global config is used.
        json_logs: A flag to enable or disable JSON-formatted logs.
                   If None, the value from the global config is used.
        log_file: A custom path for the log file. If None, the path from
                  the global config is used.
    """
    # Use config defaults if not specified
    log_level = level or config.logging.level
    use_json = json_logs if json_logs is not None else config.logging.json_logs
    log_file_path = log_file or config.logging.log_file_path
    
    # Ensure log directory exists
    log_file_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Configure structlog
    if use_json:
        processors = [
            structlog.contextvars.merge_contextvars,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.add_log_level,
            structlog.processors.JSONRenderer()
        ]
    else:
        processors = [
            structlog.contextvars.merge_contextvars,
            structlog.processors.TimeStamper(fmt="%Y-%m-%d %H:%M:%S"),
            structlog.processors.add_log_level,
            structlog.dev.ConsoleRenderer(colors=True)
        ]
    
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
    
    # Configure standard logging
    handlers = []
    
    # Console handler with Rich
    if config.logging.console_enabled:
        console = Console(stderr=True)
        console_handler = RichHandler(
            console=console,
            rich_tracebacks=True,
            tracebacks_show_locals=config.logging.include_stack_trace,
            markup=True
        )
        console_handler.setLevel(log_level)
        handlers.append(console_handler)
    
    # File handler with rotation
    if config.logging.file_enabled:
        file_handler = logging.handlers.RotatingFileHandler(
            log_file_path,
            maxBytes=config.logging.max_file_size,
            backupCount=config.logging.backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(log_level)
        
        if use_json:
            file_formatter = logging.Formatter('%(message)s')
        else:
            file_formatter = logging.Formatter(config.logging.format)
        
        file_handler.setFormatter(file_formatter)
        handlers.append(file_handler)
    
    # Configure root logger
    logging.basicConfig(
        level=log_level,
        handlers=handlers,
        force=True
    )
    
    # Set third-party library log levels
    logging.getLogger('selenium').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('pymongo').setLevel(logging.INFO)
    logging.getLogger('motor').setLevel(logging.INFO)


def get_logger(name: str, **context: Any) -> structlog.BoundLogger:
    """Retrieves a `structlog` logger, optionally binding context to it.

    Args:
        name: The name of the logger, typically the module's `__name__`.
        **context: Any additional key-value pairs to bind to the logger's context.

    Returns:
        A configured `structlog` logger instance.
    """
    logger = structlog.get_logger(name)
    if context:
        logger = logger.bind(**context)
    return logger


class LoggerMixin:
    """A mixin class that provides a convenient `logger` property to any class.

    By inheriting from this mixin, a class gains a `self.logger` property that
    automatically creates and caches a `structlog` logger named after the class.
    """
    
    @property
    def logger(self) -> structlog.BoundLogger:
        """Provides a class-specific `structlog` logger instance.

        The logger is cached on first access.
        """
        if not hasattr(self, '_logger'):
            class_name = self.__class__.__qualname__
            self._logger = get_logger(class_name)
        return self._logger
    
    def log_method_call(self, method_name: str, **kwargs: Any) -> None:
        """A helper method to log the calling of a method with its parameters.

        Args:
            method_name: The name of the method being called.
            **kwargs: The parameters passed to the method.
        """
        self.logger.debug(
            "Method called",
            method=method_name,
            **kwargs
        )
    
    def log_error(self, error: Exception, context: Optional[Dict[str, Any]] = None) -> None:
        """A helper method for logging an exception with additional context.

        Args:
            error: The exception that was caught.
            context: An optional dictionary of additional context to include in the log.
        """
        error_context = {
            "error_type": type(error).__name__,
            "error_message": str(error),
        }
        if context:
            error_context.update(context)
        
        self.logger.error(
            "Error occurred",
            **error_context,
            exc_info=config.logging.include_stack_trace
        )