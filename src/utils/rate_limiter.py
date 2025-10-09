"""Rate limiting utilities for web scraping."""

import asyncio
import time
from typing import Optional, Dict, Any
from dataclasses import dataclass, field
import structlog


logger = structlog.get_logger(__name__)


@dataclass
class RateLimitConfig:
    """Configuration for rate limiting."""
    
    requests_per_minute: int = 30
    requests_per_hour: int = 1000
    burst_size: int = 5
    min_interval: float = 1.0  # Minimum interval between requests in seconds
    
    def __post_init__(self):
        """Validate configuration."""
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
    Advanced rate limiter with multiple time windows and burst support.
    
    Features:
    - Multiple time windows (per minute, per hour)
    - Burst request support
    - Adaptive delays
    - Statistics tracking
    """
    
    def __init__(self, config: Optional[RateLimitConfig] = None):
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
        Acquire permission to make a request.
        
        Args:
            weight: Request weight (for heavy operations)
            
        Returns:
            Actual delay applied in seconds
        """
        async with self._lock:
            return await self._acquire_internal(weight)
    
    async def _acquire_internal(self, weight: int) -> float:
        """Internal acquire implementation."""
        current_time = time.time()
        delay = 0.0
        
        # Clean old request times (older than 1 hour)
        cutoff_time = current_time - 3600  # 1 hour
        self.request_times = [t for t in self.request_times if t > cutoff_time]
        
        # Check rate limits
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
        
        # Record request
        self.request_times.extend([current_time] * weight)
        self.last_request_time = current_time
        self.stats['total_requests'] += weight
        
        # Update average interval
        if len(self.request_times) > 1:
            recent_times = self.request_times[-10:]  # Last 10 requests
            if len(recent_times) > 1:
                intervals = [recent_times[i] - recent_times[i-1] 
                           for i in range(1, len(recent_times))]
                self.stats['average_interval'] = sum(intervals) / len(intervals)
        
        return delay
    
    def _check_min_interval(self, current_time: float) -> float:
        """Check minimum interval between requests."""
        if self.last_request_time is None:
            return 0.0
        
        elapsed = current_time - self.last_request_time
        if elapsed < self.config.min_interval:
            return self.config.min_interval - elapsed
        
        return 0.0
    
    def _check_per_minute_limit(self, current_time: float, weight: int) -> float:
        """Check per-minute rate limit."""
        minute_ago = current_time - 60
        recent_requests = len([t for t in self.request_times if t > minute_ago])
        
        if recent_requests + weight > self.config.requests_per_minute:
            # Find when we can make the request
            if self.request_times:
                oldest_in_window = min([t for t in self.request_times if t > minute_ago])
                return oldest_in_window + 60 - current_time + 0.1  # Small buffer
        
        return 0.0
    
    def _check_per_hour_limit(self, current_time: float, weight: int) -> float:
        """Check per-hour rate limit."""
        hour_ago = current_time - 3600
        recent_requests = len([t for t in self.request_times if t > hour_ago])
        
        if recent_requests + weight > self.config.requests_per_hour:
            # Find when we can make the request
            if self.request_times:
                oldest_in_window = min([t for t in self.request_times if t > hour_ago])
                return oldest_in_window + 3600 - current_time + 0.1  # Small buffer
        
        return 0.0
    
    def _check_burst_limit(self, current_time: float, weight: int) -> float:
        """Check burst request limit."""
        # Check last N requests within short time window (30 seconds)
        burst_window = 30
        burst_ago = current_time - burst_window
        burst_requests = len([t for t in self.request_times if t > burst_ago])
        
        if burst_requests + weight > self.config.burst_size:
            # Apply exponential backoff for burst protection
            excess = (burst_requests + weight) - self.config.burst_size
            return min(excess * 2.0, 30.0)  # Max 30 seconds delay
        
        return 0.0
    
    def _get_delay_reason(self, current_time: float, weight: int) -> str:
        """Get human-readable reason for delay."""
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
        """Get rate limiter statistics."""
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
        """Calculate rate limiter efficiency (0-100%)."""
        total = self.stats['total_requests'] + self.stats['blocked_requests']
        if total == 0:
            return 100.0
        
        return (self.stats['total_requests'] / total) * 100
    
    def reset_stats(self) -> None:
        """Reset statistics."""
        self.stats = {
            'total_requests': 0,
            'blocked_requests': 0,
            'total_wait_time': 0.0,
            'average_interval': 0.0
        }
    
    def is_available(self) -> bool:
        """Check if a request can be made immediately."""
        current_time = time.time()
        return (
            self._check_min_interval(current_time) == 0 and
            self._check_per_minute_limit(current_time, 1) == 0 and
            self._check_per_hour_limit(current_time, 1) == 0 and
            self._check_burst_limit(current_time, 1) == 0
        )


class AdaptiveRateLimiter(RateLimiter):
    """
    Rate limiter that adapts based on server response patterns.
    
    Features:
    - Automatic rate adjustment based on errors
    - Gradual rate recovery
    - Error pattern detection
    """
    
    def __init__(self, config: Optional[RateLimitConfig] = None):
        super().__init__(config)
        self.base_config = self.config
        self.error_count = 0
        self.success_count = 0
        self.last_adjustment = time.time()
        self.adjustment_factor = 1.0
    
    async def record_success(self) -> None:
        """Record a successful request."""
        self.success_count += 1
        await self._maybe_adjust_rate()
    
    async def record_error(self, error_type: str = "unknown") -> None:
        """Record a failed request."""
        self.error_count += 1
        
        # Immediate rate reduction for certain error types
        if error_type in ["rate_limit", "too_many_requests", "captcha"]:
            await self._reduce_rate(factor=2.0)
        else:
            await self._maybe_adjust_rate()
    
    async def _maybe_adjust_rate(self) -> None:
        """Adjust rate based on success/error ratio."""
        current_time = time.time()
        
        # Only adjust every 5 minutes
        if current_time - self.last_adjustment < 300:
            return
        
        total_requests = self.success_count + self.error_count
        if total_requests < 10:  # Need minimum sample size
            return
        
        error_rate = self.error_count / total_requests
        
        if error_rate > 0.2:  # >20% error rate
            await self._reduce_rate()
        elif error_rate < 0.05:  # <5% error rate
            await self._increase_rate()
        
        # Reset counters
        self.success_count = 0
        self.error_count = 0
        self.last_adjustment = current_time
    
    async def _reduce_rate(self, factor: float = 1.5) -> None:
        """Reduce request rate."""
        self.adjustment_factor *= factor
        self.adjustment_factor = min(self.adjustment_factor, 10.0)  # Max 10x slower
        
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
        """Gradually increase request rate."""
        if self.adjustment_factor <= 1.0:
            return  # Already at base rate
        
        self.adjustment_factor *= factor
        self.adjustment_factor = max(self.adjustment_factor, 1.0)  # Don't go below base
        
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