"""Prometheus-style metrics collection."""
from typing import Dict
from time import time
from collections import defaultdict
import threading


class MetricsCollector:
    """Thread-safe metrics collector."""
    
    def __init__(self):
        self._lock = threading.Lock()
        self._http_requests: Dict[str, int] = defaultdict(int)
        self._webhook_requests: Dict[str, int] = defaultdict(int)
        self._request_latencies: list[float] = []
        self._latency_buckets = [100, 500, 1000, 5000, float('inf')]
    
    def record_http_request(self, path: str, status: int) -> None:
        """Record an HTTP request."""
        with self._lock:
            key = f'{path}:{status}'
            self._http_requests[key] += 1
    
    def record_webhook_result(self, result: str) -> None:
        """Record a webhook processing result."""
        with self._lock:
            self._webhook_requests[result] += 1
    
    def record_latency(self, latency_ms: float) -> None:
        """Record request latency."""
        with self._lock:
            self._request_latencies.append(latency_ms)
            # Keep only recent latencies (last 1000 requests)
            if len(self._request_latencies) > 1000:
                self._request_latencies = self._request_latencies[-1000:]
    
    def get_metrics(self) -> str:
        """Generate Prometheus-style metrics output."""
        with self._lock:
            lines = []
            
            # HTTP requests counter
            for key, count in sorted(self._http_requests.items()):
                path, status = key.split(':', 1)
                lines.append(f'http_requests_total{{path="{path}",status="{status}"}} {count}')
            
            # Webhook requests counter
            for result, count in sorted(self._webhook_requests.items()):
                lines.append(f'webhook_requests_total{{result="{result}"}} {count}')
            
            # Latency buckets
            if self._request_latencies:
                for bucket in self._latency_buckets:
                    if bucket == float('inf'):
                        count = len(self._request_latencies)
                        lines.append(f'request_latency_ms_bucket{{le="+Inf"}} {count}')
                    else:
                        count = sum(1 for l in self._request_latencies if l <= bucket)
                        lines.append(f'request_latency_ms_bucket{{le="{int(bucket)}"}} {count}')
                lines.append(f'request_latency_ms_count {len(self._request_latencies)}')
            
            return '\n'.join(lines) + '\n'


# Global metrics instance
metrics = MetricsCollector()

