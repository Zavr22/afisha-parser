"""
Provides advanced, asynchronous rate limiting utilities for web scraping.

This module contains classes for enforcing rate limits to avoid overwhelming a
server and getting blocked. It includes a standard rate limiter with multiple
time windows and burst protection, as well as an adaptive version that can
adjust its rate based on server feedback (e.g., errors).

Classes:
- RateLimitConfig: A dataclass for configuring rate-limiting parameters.
- RateLimiter: An advanced rate limiter with per-minute, per-hour, and burst limits.
- AdaptiveRateLimiter: A subclass of RateLimiter that dynamically adjusts its
  speed based on the success and failure of requests.
"""

import asyncio
import time
from typing import Optional, Dict, Any
from dataclasses import dataclass, field
import structlog


logger = structlog.get_logger(__name__)


@dataclass
class RateLimitConfig:
    """
    A dataclass for storing rate-limiting configuration.

    Attributes:
        requests_per_minute: The maximum number of requests allowed per minute.
        requests_per_hour: The maximum number of requests allowed per hour.
        burst_size: The number of requests allowed in a short burst before
                    the limiter engages.
        min_interval: The absolute minimum time in seconds to wait between
                      any two requests.
    """
    
    requests_per_minute: int = 30
    requests_per_hour: int = 1000
    burst_size: int = 5
    min_interval: float = 1.0  # Minimum interval between requests in seconds
    
    def __post_init__(self):
        """Validates the configuration values after initialization."""
        if self.requests_per_minute <= 0:
            raise ValueError("requests_per_minute must be positive")
        if self.requests_per_hour <= 0:
            raise ValueError("requests_per_hour must be positive")
        if self.burst_size <= 0:
            raise ValueError("burst_size must be positive")
        if self.min_interval < 0:
            raise ValueError("min_interval must be non-negative")


class RateLimiter:
    """
    An advanced, asynchronous rate limiter with multiple time windows and burst support.

    This class is designed to be used in an `asyncio` environment to control the
    rate of operations, such as network requests. It enforces limits on a
    per-minute and per-hour basis, allows for short bursts of requests, and
    maintains a minimum interval between requests.

    Attributes:
        config: The `RateLimitConfig` instance for this limiter.
        stats: A dictionary containing statistics about the limiter's performance.
    """
    
    def __init__(self, config: Optional[RateLimitConfig] = None):
        """
        Initializes the RateLimiter.

        Args:
            config: A `RateLimitConfig` object. If not provided, a default
                    configuration is used.
        """
        self.config = config or RateLimitConfig()
        self.logger = structlog.get_logger(self.__class__.__name__)
        
        # Request tracking
        self.request_times: list = []
        self.last_request_time: Optional[float] = None
        
        # Statistics
        self.stats = {
            'total_requests': 0,
            'blocked_requests': 0,
            'total_wait_time': 0.0,
            'average_interval': 0.0
        }
        
        # Async lock for thread safety
        self._lock = asyncio.Lock()
    
    async def acquire(self, weight: int = 1) -> float:
        """
        Acquires permission to make a request, blocking if necessary.

        This method will wait until the configured rate limits allow for a new
        request to be made.

        Args:
            weight: The "weight" of the request. Heavier operations can be
                    assigned a higher weight, counting as multiple requests.
            
        Returns:
            The duration in seconds that the method had to wait.
        """
        async with self._lock:
            return await self._acquire_internal(weight)
    
    async def _acquire_internal(self, weight: int) -> float:
        """Internal implementation of the acquire logic."""
        current_time = time.time()
        delay = 0.0
        
        # Clean old request times (older than 1 hour)
        cutoff_time = current_time - 3600  # 1 hour
        self.request_times = [t for t in self.request_times if t > cutoff_time]
        
        # Check all rate limit rules and determine the necessary delay
        delay = max(
            self._check_min_interval(current_time),
            self._check_per_minute_limit(current_time, weight),
            self._check_per_hour_limit(current_time, weight),
            self._check_burst_limit(current_time, weight)
        )
        
        if delay > 0:
            self.stats['blocked_requests'] += 1
            self.stats['total_wait_time'] += delay
            
            self.logger.debug(
                "Rate limit delay applied",
                delay=f"{delay:.2f}s",
                reason=self._get_delay_reason(current_time, weight)
            )
            
            await asyncio.sleep(delay)
            current_time = time.time()
        
        # Record the request timestamp(s)
        self.request_times.extend([current_time] * weight)
        self.last_request_time = current_time
        self.stats['total_requests'] += weight
        
        # Update average interval statistic
        if len(self.request_times) > 1:
            recent_times = self.request_times[-10:]  # Last 10 requests
            if len(recent_times) > 1:
                intervals = [recent_times[i] - recent_times[i-1] 
                           for i in range(1, len(recent_times))]
                self.stats['average_interval'] = sum(intervals) / len(intervals)
        
        return delay
    
    def _check_min_interval(self, current_time: float) -> float:
        """Calculates the delay needed to enforce the minimum interval."""
        if self.last_request_time is None:
            return 0.0
        
        elapsed = current_time - self.last_request_time
        if elapsed < self.config.min_interval:
            return self.config.min_interval - elapsed
        
        return 0.0
    
    def _check_per_minute_limit(self, current_time: float, weight: int) -> float:
        """Calculates the delay needed to enforce the per-minute limit."""
        minute_ago = current_time - 60
        recent_requests = len([t for t in self.request_times if t > minute_ago])
        
        if recent_requests + weight > self.config.requests_per_minute:
            # Find when the oldest request in the window expires to know when we can proceed.
            if self.request_times:
                oldest_in_window = min([t for t in self.request_times if t > minute_ago])
                return oldest_in_window + 60 - current_time + 0.1  # Small buffer
        
        return 0.0
    
    def _check_per_hour_limit(self, current_time: float, weight: int) -> float:
        """Calculates the delay needed to enforce the per-hour limit."""
        hour_ago = current_time - 3600
        recent_requests = len([t for t in self.request_times if t > hour_ago])
        
        if recent_requests + weight > self.config.requests_per_hour:
            # Find when the oldest request in the window expires.
            if self.request_times:
                oldest_in_window = min([t for t in self.request_times if t > hour_ago])
                return oldest_in_window + 3600 - current_time + 0.1  # Small buffer
        
        return 0.0
    
    def _check_burst_limit(self, current_time: float, weight: int) -> float:
        """Calculates the delay needed to enforce the burst limit."""
        # Check last N requests within a short time window (e.g., 30 seconds)
        burst_window = 30
        burst_ago = current_time - burst_window
        burst_requests = len([t for t in self.request_times if t > burst_ago])
        
        if burst_requests + weight > self.config.burst_size:
            # Apply exponential backoff for burst protection to penalize rapid firing.
            excess = (burst_requests + weight) - self.config.burst_size
            return min(excess * 2.0, 30.0)  # Max 30 seconds delay
        
        return 0.0
    
    def _get_delay_reason(self, current_time: float, weight: int) -> str:
        """Determines the human-readable reason for a delay."""
        reasons = []
        
        if self._check_min_interval(current_time) > 0:
            reasons.append("min_interval")
        
        if self._check_per_minute_limit(current_time, weight) > 0:
            reasons.append("per_minute_limit")
        
        if self._check_per_hour_limit(current_time, weight) > 0:
            reasons.append("per_hour_limit")
        
        if self._check_burst_limit(current_time, weight) > 0:
            reasons.append("burst_protection")
        
        return ", ".join(reasons) if reasons else "unknown"
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Retrieves the current statistics for the rate limiter.

        Returns:
            A dictionary containing performance metrics like current request rates,
            total wait time, and efficiency.
        """
        current_time = time.time()
        
        # Calculate current rates
        minute_ago = current_time - 60
        hour_ago = current_time - 3600
        
        current_minute_rate = len([t for t in self.request_times if t > minute_ago])
        current_hour_rate = len([t for t in self.request_times if t > hour_ago])
        
        stats = self.stats.copy()
        stats.update({
            'current_minute_rate': current_minute_rate,
            'current_hour_rate': current_hour_rate,
            'requests_in_queue': len(self.request_times),
            'efficiency': self._calculate_efficiency()
        })
        
        return stats
    
    def _calculate_efficiency(self) -> float:
        """Calculates the efficiency of the rate limiter (0-100%)."""
        total = self.stats['total_requests'] + self.stats['blocked_requests']
        if total == 0:
            return 100.0
        
        return (self.stats['total_requests'] / total) * 100
    
    def reset_stats(self) -> None:
        """Resets all performance statistics to zero."""
        self.stats = {
            'total_requests': 0,
            'blocked_requests': 0,
            'total_wait_time': 0.0,
            'average_interval': 0.0
        }
    
    def is_available(self) -> bool:
        """
        Checks if a request can be made immediately without any delay.

        Returns:
            True if a request would be processed without waiting, False otherwise.
        """
        current_time = time.time()
        return (
            self._check_min_interval(current_time) == 0 and
            self._check_per_minute_limit(current_time, 1) == 0 and
            self._check_per_hour_limit(current_time, 1) == 0 and
            self._check_burst_limit(current_time, 1) == 0
        )


class AdaptiveRateLimiter(RateLimiter):
    """
    A rate limiter that adapts its speed based on server response patterns.

    This class extends `RateLimiter` by adding logic to automatically slow down
    when errors are detected (especially rate-limiting or CAPTCHA errors) and
    to gradually speed up again when operations are consistently successful.

    This helps in automatically finding a safe request rate without manual tuning.
    """
    
    def __init__(self, config: Optional[RateLimitConfig] = None):
        """
        Initializes the AdaptiveRateLimiter.

        Args:
            config: A `RateLimitConfig` object to use as the base rate.
        """
        super().__init__(config)
        self.base_config = self.config
        self.error_count = 0
        self.success_count = 0
        self.last_adjustment = time.time()
        self.adjustment_factor = 1.0
    
    async def record_success(self) -> None:
        """
        Records a successful operation.

        After a successful operation, the limiter may decide to gradually
        increase the request rate if the error rate has been low.
        """
        self.success_count += 1
        await self._maybe_adjust_rate()
    
    async def record_error(self, error_type: str = "unknown") -> None:
        """
        Records a failed operation.

        If the error is indicative of rate-limiting (e.g., 'rate_limit', 'captcha'),
        the limiter will immediately reduce its rate. For other errors, it
        contributes to the overall error rate which is checked periodically.

        Args:
            error_type: A string identifying the type of error.
        """
        self.error_count += 1
        
        # Immediate rate reduction for critical error types
        if error_type in ["rate_limit", "too_many_requests", "captcha"]:
            await self._reduce_rate(factor=2.0)
        else:
            await self._maybe_adjust_rate()
    
    async def _maybe_adjust_rate(self) -> None:
        """Periodically adjusts the rate based on the recent success/error ratio."""
        current_time = time.time()
        
        # Only adjust periodically (e.g., every 5 minutes)
        if current_time - self.last_adjustment < 300:
            return
        
        total_requests = self.success_count + self.error_count
        if total_requests < 10:  # Don't adjust without a minimum sample size
            return
        
        error_rate = self.error_count / total_requests
        
        if error_rate > 0.2:  # If error rate is high, slow down
            await self._reduce_rate()
        elif error_rate < 0.05:  # If error rate is low, speed up
            await self._increase_rate()
        
        # Reset counters for the next adjustment window
        self.success_count = 0
        self.error_count = 0
        self.last_adjustment = current_time
    
    async def _reduce_rate(self, factor: float = 1.5) -> None:
        """Reduces the request rate by increasing delays and lowering limits."""
        self.adjustment_factor *= factor
        self.adjustment_factor = min(self.adjustment_factor, 10.0)  # Cap the slowdown
        
        self.config.min_interval = self.base_config.min_interval * self.adjustment_factor
        self.config.requests_per_minute = max(
            1, 
            int(self.base_config.requests_per_minute / self.adjustment_factor)
        )
        
        self.logger.warning(
            "Rate reduced due to errors",
            adjustment_factor=self.adjustment_factor,
            new_min_interval=self.config.min_interval,
            new_requests_per_minute=self.config.requests_per_minute
        )
    
    async def _increase_rate(self, factor: float = 0.9) -> None:
        """Gradually increases the request rate back towards the base configuration."""
        if self.adjustment_factor <= 1.0:
            return  # Already at or faster than base rate
        
        self.adjustment_factor *= factor
        self.adjustment_factor = max(self.adjustment_factor, 1.0)  # Don't go faster than base
        
        self.config.min_interval = self.base_config.min_interval * self.adjustment_factor
        self.config.requests_per_minute = min(
            self.base_config.requests_per_minute,
            int(self.base_config.requests_per_minute / self.adjustment_factor)
        )
        
        self.logger.info(
            "Rate increased due to low error rate",
            adjustment_factor=self.adjustment_factor,
            new_min_interval=self.config.min_interval,
            new_requests_per_minute=self.config.requests_per_minute
        )