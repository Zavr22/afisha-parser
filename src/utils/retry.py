"""Retry utilities with exponential backoff."""

import asyncio
import random
import time
from functools import wraps
from typing import Type, Tuple, Callable, Any, Optional, Union, Awaitable
from dataclasses import dataclass

from tenacity import (
    Retrying, 
    stop_after_attempt, 
    wait_exponential, 
    wait_fixed, 
    retry_if_exception_type,
    before_sleep_log,
    after_log
)
import structlog

from ..exceptions import ScraperException, DatabaseException, ServiceException


logger = structlog.get_logger(__name__)


@dataclass
class RetryConfig:
    """Configuration for retry behavior."""
    
    max_attempts: int = 3
    base_delay: float = 1.0
    max_delay: float = 60.0
    exponential_base: float = 2.0
    jitter: bool = True
    
    # Exception types to retry on
    retryable_exceptions: Tuple[Type[Exception], ...] = (
        ScraperException,
        DatabaseException, 
        ServiceException,
        ConnectionError,
        TimeoutError,
    )
    
    def __post_init__(self):
        """Validate configuration."""
        if self.max_attempts < 1:
            raise ValueError("max_attempts must be at least 1")
        if self.base_delay < 0:
            raise ValueError("base_delay must be non-negative")
        if self.max_delay < self.base_delay:
            raise ValueError("max_delay must be greater than or equal to base_delay")


def retry_with_backoff(
    config: Optional[RetryConfig] = None,
    logger_name: Optional[str] = None
) -> Callable:
    """
    Decorator for adding retry logic with exponential backoff.
    
    Args:
        config: Retry configuration
        logger_name: Logger name for retry events
        
    Returns:
        Decorated function with retry logic
    """
    if config is None:
        config = RetryConfig()
    
    retry_logger = structlog.get_logger(logger_name or __name__)
    
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            """Wrapper for synchronous functions."""
            retryer = Retrying(
                stop=stop_after_attempt(config.max_attempts),
                wait=wait_exponential(
                    multiplier=config.base_delay,
                    max=config.max_delay,
                    exp_base=config.exponential_base
                ),
                retry=retry_if_exception_type(config.retryable_exceptions),
                before_sleep=before_sleep_log(retry_logger.warning, log_level="WARNING"),
                after=after_log(retry_logger.info, log_level="INFO")
            )
            
            return retryer(func, *args, **kwargs)
        
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            """Wrapper for asynchronous functions."""
            for attempt in range(config.max_attempts):
                try:
                    return await func(*args, **kwargs)
                except config.retryable_exceptions as e:
                    if attempt == config.max_attempts - 1:
                        retry_logger.error(
                            "All retry attempts exhausted",
                            function=func.__name__,
                            attempts=config.max_attempts,
                            error=str(e)
                        )
                        raise
                    
                    # Calculate delay with exponential backoff and jitter
                    delay = config.base_delay * (config.exponential_base ** attempt)
                    delay = min(delay, config.max_delay)
                    
                    if config.jitter:
                        delay = delay * (0.5 + random.random() * 0.5)
                    
                    retry_logger.warning(
                        "Retrying after error",
                        function=func.__name__,
                        attempt=attempt + 1,
                        max_attempts=config.max_attempts,
                        delay=f"{delay:.2f}s",
                        error=str(e)
                    )
                    
                    await asyncio.sleep(delay)
        
        # Return appropriate wrapper based on function type
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def simple_retry(
    max_attempts: int = 3,
    delay: float = 1.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,)
) -> Callable:
    """
    Simple retry decorator without exponential backoff.
    
    Args:
        max_attempts: Maximum number of attempts
        delay: Fixed delay between attempts
        exceptions: Exception types to retry on
        
    Returns:
        Decorated function
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt == max_attempts - 1:
                        logger.error(
                            "Simple retry exhausted",
                            function=func.__name__,
                            attempts=max_attempts,
                            error=str(e)
                        )
                        raise
                    
                    logger.debug(
                        "Simple retry attempt",
                        function=func.__name__,
                        attempt=attempt + 1,
                        delay=delay
                    )
                    time.sleep(delay)
            
            # This should never be reached, but just in case
            if last_exception:
                raise last_exception
                
        return wrapper
    return decorator


class RetryManager:
    """Manager for retry operations with statistics tracking."""
    
    def __init__(self, config: Optional[RetryConfig] = None):
        self.config = config or RetryConfig()
        self.stats = {
            'total_attempts': 0,
            'successful_operations': 0,
            'failed_operations': 0,
            'total_retry_time': 0.0
        }
        self.logger = structlog.get_logger(self.__class__.__name__)
    
    def reset_stats(self) -> None:
        """Reset retry statistics."""
        self.stats = {key: 0 if not isinstance(value, float) else 0.0 
                     for key, value in self.stats.items()}
    
    def get_success_rate(self) -> float:
        """Get success rate as percentage."""
        total_ops = self.stats['successful_operations'] + self.stats['failed_operations']
        if total_ops == 0:
            return 100.0
        return (self.stats['successful_operations'] / total_ops) * 100
    
    async def execute_with_retry(
        self, 
        operation: Callable[..., Awaitable[Any]], 
        *args, 
        **kwargs
    ) -> Any:
        """
        Execute operation with retry logic and statistics tracking.
        
        Args:
            operation: Async operation to execute
            *args: Operation arguments
            **kwargs: Operation keyword arguments
            
        Returns:
            Operation result
        """
        start_time = time.time()
        
        for attempt in range(self.config.max_attempts):
            self.stats['total_attempts'] += 1
            
            try:
                result = await operation(*args, **kwargs)
                self.stats['successful_operations'] += 1
                return result
                
            except self.config.retryable_exceptions as e:
                if attempt == self.config.max_attempts - 1:
                    self.stats['failed_operations'] += 1
                    self.stats['total_retry_time'] += time.time() - start_time
                    self.logger.error(
                        "Operation failed after all retries",
                        operation=operation.__name__,
                        attempts=self.config.max_attempts,
                        error=str(e)
                    )
                    raise
                
                # Calculate delay
                delay = self.config.base_delay * (self.config.exponential_base ** attempt)
                delay = min(delay, self.config.max_delay)
                
                if self.config.jitter:
                    delay = delay * (0.5 + random.random() * 0.5)
                
                self.logger.warning(
                    "Operation failed, retrying",
                    operation=operation.__name__,
                    attempt=attempt + 1,
                    delay=f"{delay:.2f}s",
                    error=str(e)
                )
                
                await asyncio.sleep(delay)
        
        # Update total retry time
        self.stats['total_retry_time'] += time.time() - start_time