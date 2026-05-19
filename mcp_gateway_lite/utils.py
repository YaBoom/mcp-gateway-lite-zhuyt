"""
Utility Functions
================

Common utilities used across the gateway.
"""

import os
import secrets
import hashlib
from typing import Dict, Any, Optional
from datetime import datetime
import json
import yaml


def generate_id(prefix: str = "id") -> str:
    """Generate a unique identifier"""
    return f"{prefix}_{secrets.token_urlsafe(8)}"


def hash_string(s: str) -> str:
    """Hash a string using SHA256"""
    return hashlib.sha256(s.encode()).hexdigest()


def load_yaml_file(path: str) -> Dict[str, Any]:
    """Load a YAML file safely"""
    with open(path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f) or {}


def load_json_file(path: str) -> Dict[str, Any]:
    """Load a JSON file"""
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_yaml_file(data: Dict[str, Any], path: str) -> None:
    """Save data to a YAML file"""
    with open(path, 'w', encoding='utf-8') as f:
        yaml.dump(data, f, default_flow_style=False, allow_unicode=True)


def save_json_file(data: Dict[str, Any], path: str, indent: int = 2) -> None:
    """Save data to a JSON file"""
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=indent, ensure_ascii=False)


def get_env_bool(key: str, default: bool = False) -> bool:
    """Get boolean value from environment variable"""
    value = os.getenv(key, str(default)).lower()
    return value in ('true', '1', 'yes', 'on')


def get_env_int(key: str, default: int = 0) -> int:
    """Get integer value from environment variable"""
    try:
        return int(os.getenv(key, str(default)))
    except ValueError:
        return default


def get_env_float(key: str, default: float = 0.0) -> float:
    """Get float value from environment variable"""
    try:
        return float(os.getenv(key, str(default)))
    except ValueError:
        return default


def get_env_list(key: str, separator: str = ',') -> list:
    """Get list value from environment variable"""
    value = os.getenv(key, '')
    if not value:
        return []
    return [item.strip() for item in value.split(separator) if item.strip()]


def timestamp_now() -> str:
    """Get current timestamp in ISO format"""
    return datetime.utcnow().isoformat()


def mask_sensitive_data(data: Dict[str, Any], sensitive_keys: set = None) -> Dict[str, Any]:
    """
    Mask sensitive data in a dictionary.
    
    Args:
        data: Dictionary to mask
        sensitive_keys: Set of keys to mask (default: api_key, password, token, secret)
    
    Returns:
        Dictionary with sensitive values masked
    """
    if sensitive_keys is None:
        sensitive_keys = {'api_key', 'password', 'token', 'secret', 'authorization'}
    
    masked = data.copy()
    for key in masked:
        if key.lower() in sensitive_keys:
            masked[key] = '***MASKED***'
    
    return masked


def validate_url(url: str) -> bool:
    """Validate if a string is a valid URL"""
    return url.startswith(('http://', 'https://', 'ws://', 'wss://'))


def format_latency(latency_ms: float) -> str:
    """Format latency for display"""
    if latency_ms < 1000:
        return f"{latency_ms:.2f}ms"
    else:
        return f"{latency_ms / 1000:.2f}s"


def calculate_percentile(values: list, percentile: float = 95) -> float:
    """Calculate percentile of a list of values"""
    if not values:
        return 0.0
    
    sorted_values = sorted(values)
    index = int(len(sorted_values) * percentile / 100)
    return sorted_values[min(index, len(sorted_values) - 1)]


class RateLimiter:
    """Simple in-memory rate limiter"""
    
    def __init__(self, max_requests: int = 100, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests: Dict[str, list] = {}
    
    def is_allowed(self, key: str) -> bool:
        """Check if request is allowed for given key"""
        now = datetime.utcnow()
        cutoff = now.timestamp() - self.window_seconds
        
        # Clean old requests
        if key in self.requests:
            self.requests[key] = [ts for ts in self.requests[key] if ts > cutoff]
        else:
            self.requests[key] = []
        
        # Check limit
        if len(self.requests[key]) >= self.max_requests:
            return False
        
        # Record request
        self.requests[key].append(now.timestamp())
        return True
    
    def get_remaining(self, key: str) -> int:
        """Get remaining requests for key"""
        cutoff = datetime.utcnow().timestamp() - self.window_seconds
        if key not in self.requests:
            return self.max_requests
        
        current = len([ts for ts in self.requests[key] if ts > cutoff])
        return max(0, self.max_requests - current)
