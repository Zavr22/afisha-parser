"""
Provides robust retry utilities with exponential backoff and jitter.

This module offers flexible mechanisms to automatically retry failing operations,
which is crucial for building resilient applications that interact with unreliable
network services. It provides a decorator for easily wrapping functions and a
manager class for more programmatic control.

Key Features:
- Configurable number of attempts, delays, and backoff strategy.
- Support for both synchronous and asynchronous functions.
- Jitter to prevent the "thundering herd" problem.
- Selective retries based on specific exception types.
- A `RetryManager` class for executing operations with retry logic and tracking
  success/failure statistics.
"""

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
    """
    A dataclass for storing retry behavior configuration.

    Attributes:
        max_attempts: The maximum number of times to attempt an operation.
        base_delay: The initial delay in seconds for the first retry.
        max_delay: The maximum possible delay in seconds between retries.
        exponential_base: The base used for calculating exponential backoff.
        jitter: If True, a random jitter is applied to the delay to spread out retries.
        retryable_exceptions: A tuple of exception classes that should trigger a retry.
    """
    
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
        """Validates the configuration after initialization."""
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
    A decorator that adds retry logic with exponential backoff to a function.

    This decorator can wrap both synchronous and asynchronous functions, automatically
    applying the appropriate retry mechanism. For synchronous functions, it uses the
    `tenacity` library. For asynchronous functions, it uses a custom implementation
    to ensure non-blocking waits.

    Args:
        config: An optional `RetryConfig` object to customize retry behavior.
                If None, a default configuration is used.
        logger_name: An optional name for the logger to use for retry events.
        
    Returns:
        A decorated function that will automatically retry on specified exceptions.
    """
    if config is None:
        config = RetryConfig()
    
    retry_logger = structlog.get_logger(logger_name or __name__)
    
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            """Wrapper for synchronous functions using tenacity."""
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
            """Wrapper for asynchronous functions with a custom retry loop."""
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
        
        # Return the appropriate wrapper based on the function type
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
    A simple retry decorator that uses a fixed delay between attempts.

    This decorator is suitable for synchronous functions where exponential
    backoff is not required.

    Args:
        max_attempts: The maximum number of times to attempt the function.
        delay: The fixed delay in seconds to wait between attempts.
        exceptions: A tuple of exception types that should trigger a retry.
        
    Returns:
        A decorated function with simple retry logic.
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
            
            # This should not be reached, but is included for safety
            if last_exception:
                raise last_exception
                
        return wrapper
    return decorator


class RetryManager:
    """
    A manager for executing operations with retry logic and tracking statistics.

    This class provides a programmatic way to handle retries, which is useful
    when a decorator is not flexible enough. It also maintains statistics about
    the outcomes of the operations it manages.

    Attributes:
        config: The `RetryConfig` object that governs the retry behavior.
        stats: A dictionary containing statistics about the retry operations.
    """
    
    def __init__(self, config: Optional[RetryConfig] = None):
        """
        Initializes the RetryManager.

        Args:
            config: An optional `RetryConfig` object. If None, a default
                    configuration is used.
        """
        self.config = config or RetryConfig()
        self.stats = {
            'total_attempts': 0,
            'successful_operations': 0,
            'failed_operations': 0,
            'total_retry_time': 0.0
        }
        self.logger = structlog.get_logger(self.__class__.__name__)
    
    def reset_stats(self) -> None:
        """Resets all retry statistics to their initial zero values."""
        self.stats = {key: 0 if not isinstance(value, float) else 0.0 
                     for key, value in self.stats.items()}
    
    def get_success_rate(self) -> float:
        """
        Calculates the success rate of operations managed by this instance.

        Returns:
            The success rate as a percentage (0.0 to 100.0).
        """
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
        Executes an asynchronous operation with the configured retry logic.

        This method will attempt the operation up to `max_attempts` times,
        with exponential backoff between attempts if it fails with a
        retryable exception. It also updates the internal statistics.
        
        Args:
            operation: The asynchronous function or coroutine to execute.
            *args: Positional arguments to pass to the operation.
            **kwargs: Keyword arguments to pass to the operation.
            
        Returns:
            The result of the operation if it succeeds.

        Raises:
            The last exception encountered if all retry attempts fail.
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