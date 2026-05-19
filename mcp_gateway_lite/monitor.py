"""
Monitoring and Metrics Module
=============================

Provides Prometheus metrics and observability features.
"""

import time
from typing import Dict, List, Optional
from collections import defaultdict
from datetime import datetime, timedelta
import asyncio

from prometheus_client import Counter, Histogram, Gauge, Info
import structlog

from mcp_gateway_lite.config import MonitorConfig


# Prometheus Metrics
REQUEST_COUNT = Counter(
    'mcp_gateway_requests_total',
    'Total number of requests',
    ['server', 'method', 'status']
)

REQUEST_LATENCY = Histogram(
    'mcp_gateway_request_latency_seconds',
    'Request latency in seconds',
    ['server', 'method'],
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.5, 5.0, 10.0]
)

ACTIVE_CONNECTIONS = Gauge(
    'mcp_gateway_active_connections',
    'Number of active connections',
    ['server']
)

SERVER_HEALTH = Gauge(
    'mcp_gateway_server_health',
    'Server health status (1=healthy, 0=unhealthy)',
    ['server']
)

GATEWAY_INFO = Info(
    'mcp_gateway_info',
    'Gateway information'
)

ERROR_COUNT = Counter(
    'mcp_gateway_errors_total',
    'Total number of errors',
    ['server', 'error_type']
)


class MetricsCollector:
    """Collects and aggregates metrics"""
    
    def __init__(self):
        self.request_times: Dict[str, List[float]] = defaultdict(list)
        self.error_counts: Dict[str, int] = defaultdict(int)
        self._lock = asyncio.Lock()
    
    async def record_request(
        self, 
        server: str, 
        method: str, 
        status: str,
        latency: float
    ):
        """Record a request metric"""
        async with self._lock:
            # Update Prometheus metrics
            REQUEST_COUNT.labels(server=server, method=method, status=status).inc()
            REQUEST_LATENCY.labels(server=server, method=method).observe(latency)
            
            # Store for aggregation
            key = f"{server}:{method}"
            self.request_times[key].append(latency)
            
            # Keep only last 1000 requests per key
            if len(self.request_times[key]) > 1000:
                self.request_times[key] = self.request_times[key][-1000:]
    
    async def record_error(self, server: str, error_type: str):
        """Record an error"""
        async with self._lock:
            ERROR_COUNT.labels(server=server, error_type=error_type).inc()
            self.error_counts[f"{server}:{error_type}"] += 1
    
    async def get_stats(self) -> Dict:
        """Get aggregated statistics"""
        async with self._lock:
            stats = {
                "avg_latencies": {},
                "error_rates": {}
            }
            
            # Calculate average latencies
            for key, times in self.request_times.items():
                if times:
                    stats["avg_latencies"][key] = sum(times) / len(times)
            
            # Error rates (errors per minute - simplified)
            stats["error_rates"] = dict(self.error_counts)
            
            return stats


class Monitor:
    """
    Monitoring Manager
    
    Features:
    - Prometheus metrics export
    - Structured logging
    - Request tracking
    - Error tracking
    """
    
    def __init__(self, config: MonitorConfig):
        self.config = config
        self.collector = MetricsCollector()
        self.logger = structlog.get_logger()
        
        # Configure logging
        structlog.configure(
            processors=[
                structlog.stdlib.filter_by_level,
                structlog.stdlib.add_logger_name,
                structlog.stdlib.add_log_level,
                structlog.stdlib.PositionalArgumentsFormatter(),
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.processors.StackInfoRenderer(),
                structlog.processors.format_exc_info,
                structlog.processors.UnicodeDecoder(),
                structlog.processors.JSONRenderer()
            ],
            wrapper_class=structlog.stdlib.BoundLogger,
            context_class=dict,
            logger_factory=structlog.stdlib.LoggerFactory(),
            cache_logger_on_first_use=True,
        )
        
        # Set gateway info
        GATEWAY_INFO.info({
            'version': '0.1.0',
            'monitoring_enabled': str(config.enabled)
        })
    
    async def track_request(
        self,
        server: str,
        method: str,
        status: str,
        latency: float,
        metadata: Optional[Dict] = None
    ):
        """Track a request"""
        if not self.config.enabled:
            return
        
        await self.collector.record_request(server, method, status, latency)
        
        if self.config.track_request_latency:
            self.logger.info(
                "request_tracked",
                server=server,
                method=method,
                status=status,
                latency_ms=latency * 1000,
                metadata=metadata or {}
            )
    
    async def track_error(
        self,
        server: str,
        error_type: str,
        error_message: str,
        metadata: Optional[Dict] = None
    ):
        """Track an error"""
        if not self.config.enabled:
            return
        
        await self.collector.record_error(server, error_type)
        
        if self.config.track_error_rates:
            self.logger.error(
                "error_tracked",
                server=server,
                error_type=error_type,
                error_message=error_message,
                metadata=metadata or {}
            )
    
    def set_server_health(self, server: str, healthy: bool):
        """Update server health gauge"""
        SERVER_HEALTH.labels(server=server).set(1 if healthy else 0)
    
    def increment_connections(self, server: str):
        """Increment active connections counter"""
        ACTIVE_CONNECTIONS.labels(server=server).inc()
    
    def decrement_connections(self, server: str):
        """Decrement active connections counter"""
        ACTIVE_CONNECTIONS.labels(server=server).dec()
    
    async def get_metrics(self) -> Dict:
        """Get all metrics"""
        stats = await self.collector.get_stats()
        
        return {
            "metrics": stats,
            "config": {
                "enabled": self.config.enabled,
                "metrics_port": self.config.metrics_port,
                "log_level": self.config.log_level
            }
        }
    
    def log(self, level: str, message: str, **kwargs):
        """Log a message with structured data"""
        log_func = getattr(self.logger, level.lower(), self.logger.info)
        log_func(message, **kwargs)
