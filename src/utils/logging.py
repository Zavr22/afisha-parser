"""
Enhanced logging utilities with structured logging support via structlog.

This module provides a comprehensive logging setup for the application,
integrating `structlog` for structured, context-aware logging with the
standard `logging` module. It supports both human-readable console output
(using `rich`) and machine-readable JSON output for files.

Key Features:
- `setup_logging`: A single function to configure the entire logging system based
  on application settings.
- `get_logger`: A helper to retrieve a configured `structlog` logger.
- `LoggerMixin`: A convenience mixin to easily add a logger to any class.
- Console logging with `rich` for beautiful, readable output.
- Optional JSON-formatted file logging for easy parsing by log aggregators.
- Automatic log rotation for file-based logs.
- Configuration-driven control over log levels, handlers, and formats.
"""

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
    """
    Sets up a comprehensive logging configuration for the application.

    This function initializes `structlog` and the standard `logging` module.
    It can be configured to output to the console (with rich formatting) and/or
    a rotating log file (in plain text or JSON format).

    The configuration is primarily driven by the global `config` object but can
    be overridden by the function arguments.

    Args:
        level: The minimum log level to capture (e.g., "INFO", "DEBUG").
               Overrides the value from the global config.
        json_logs: If True, file logs will be in JSON format. If False, plain text.
                   Overrides the value from the global config.
        log_file: The path to the log file. Overrides the value from the global config.
    """
    # Use config defaults if not specified
    log_level = level or config.logging.level
    use_json = json_logs if json_logs is not None else config.logging.json_logs
    log_file_path = log_file or config.logging.log_file_path
    
    # Ensure log directory exists
    log_file_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Configure structlog processors based on whether JSON output is desired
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
    
    # Configure standard logging handlers
    handlers = []
    
    # Console handler with Rich for pretty, colorful output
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
    
    # File handler with rotation for persistent logs
    if config.logging.file_enabled:
        file_handler = logging.handlers.RotatingFileHandler(
            log_file_path,
            maxBytes=config.logging.max_file_size,
            backupCount=config.logging.backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(log_level)
        
        # Use a simple formatter for JSON, a detailed one for text
        if use_json:
            file_formatter = logging.Formatter('%(message)s')
        else:
            file_formatter = logging.Formatter(config.logging.format)
        
        file_handler.setFormatter(file_formatter)
        handlers.append(file_handler)
    
    # Configure the root logger with the created handlers
    logging.basicConfig(
        level=log_level,
        handlers=handlers,
        force=True  # Override any existing configuration
    )
    
    # Quieten down noisy third-party libraries
    logging.getLogger('selenium').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('pymongo').setLevel(logging.INFO)
    logging.getLogger('motor').setLevel(logging.INFO)


def get_logger(name: str, **context: Any) -> structlog.BoundLogger:
    """
    Retrieves a configured structlog logger, optionally binding context to it.

    This is the preferred way to get a logger instance within the application.

    Args:
        name: The name for the logger, typically the module's `__name__`.
        **context: Any additional key-value pairs to bind to the logger's context.
                   These will be included in all log entries from this logger.
        
    Returns:
        A configured `structlog.BoundLogger` instance.
    """
    logger = structlog.get_logger(name)
    if context:
        logger = logger.bind(**context)
    return logger


class LoggerMixin:
    """
    A mixin class to conveniently add a `logger` property to any class.

    By inheriting from this mixin, a class gains a `self.logger` property
    that provides a `structlog` logger automatically configured with the
    class's name.

    Example:
        class MyService(LoggerMixin):
            def do_something(self):
                self.logger.info("Doing something...")
    """
    
    @property
    def logger(self) -> structlog.BoundLogger:
        """
        Provides a class-specific `structlog.BoundLogger` instance.

        The logger is cached in the `_logger` attribute on its first use.
        The logger's name is automatically set to the fully qualified name
        of the class.
        """
        if not hasattr(self, '_logger'):
            class_name = self.__class__.__qualname__
            self._logger = get_logger(class_name)
        return self._logger
    
    def log_method_call(self, method_name: str, **kwargs: Any) -> None:
        """
        Logs a debug message for a method call, including its parameters.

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
        """
        Logs an error with detailed context.

        This method standardizes error logging, capturing the error type, message,
        and any additional relevant context.

        Args:
            error: The exception object that was caught.
            context: An optional dictionary of extra context to include in the log.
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