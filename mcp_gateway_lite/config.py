"""
Configuration Management Module
===============================

Manages gateway configuration with support for:
- YAML/JSON configuration files
- Environment variables
- Runtime configuration updates
"""

import os
from typing import Dict, List, Optional, Any
from pathlib import Path
from pydantic import BaseModel, Field, field_validator
from pydantic_settings import BaseSettings
import yaml
import json


class MCPServerConfig(BaseModel):
    """Configuration for a single MCP server"""
    
    name: str = Field(..., description="Server name for identification")
    url: str = Field(..., description="MCP server URL (stdio/http/sse)")
    transport: str = Field(default="http", description="Transport protocol: stdio, http, sse")
    enabled: bool = Field(default=True, description="Whether server is active")
    timeout: int = Field(default=30, description="Request timeout in seconds")
    max_retries: int = Field(default=3, description="Maximum retry attempts")
    headers: Optional[Dict[str, str]] = Field(default=None, description="Custom headers for HTTP transport")
    env: Optional[Dict[str, str]] = Field(default=None, description="Environment variables for stdio transport")
    
    @field_validator('transport')
    @classmethod
    def validate_transport(cls, v: str) -> str:
        allowed = ['stdio', 'http', 'sse']
        if v not in allowed:
            raise ValueError(f"Transport must be one of {allowed}, got {v}")
        return v


class AuthConfig(BaseModel):
    """Authentication configuration"""
    
    enabled: bool = Field(default=True, description="Enable authentication")
    jwt_secret: str = Field(default="change-me-in-production", description="JWT secret key")
    jwt_algorithm: str = Field(default="HS256", description="JWT algorithm")
    access_token_expire_minutes: int = Field(default=30, description="Token expiration time")
    
    # API Key authentication
    api_keys: Dict[str, List[str]] = Field(
        default_factory=lambda: {"admin": ["read", "write", "admin"]},
        description="API keys and their permissions"
    )


class MonitorConfig(BaseModel):
    """Monitoring configuration"""
    
    enabled: bool = Field(default=True, description="Enable monitoring")
    metrics_port: int = Field(default=9090, description="Prometheus metrics port")
    log_level: str = Field(default="INFO", description="Logging level")
    log_format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="Log format string"
    )
    track_request_latency: bool = Field(default=True, description="Track request latency")
    track_error_rates: bool = Field(default=True, description="Track error rates")


class AuditConfig(BaseModel):
    """Audit logging configuration"""
    
    enabled: bool = Field(default=True, description="Enable audit logging")
    storage: str = Field(default="sqlite", description="Storage backend: sqlite, file, memory")
    database_path: str = Field(default="audit.db", description="Database file path for SQLite")
    retention_days: int = Field(default=90, description="Audit log retention days")
    log_requests: bool = Field(default=True, description="Log all requests")
    log_responses: bool = Field(default=False, description="Log responses (may contain sensitive data)")


class GatewayConfig(BaseSettings):
    """Main gateway configuration"""
    
    # Gateway basic settings
    name: str = Field(default="MCP Gateway Lite", description="Gateway name")
    host: str = Field(default="0.0.0.0", description="Gateway host")
    port: int = Field(default=8000, description="Gateway port")
    debug: bool = Field(default=False, description="Enable debug mode")
    
    # MCP servers
    servers: Dict[str, MCPServerConfig] = Field(
        default_factory=dict,
        description="MCP server configurations"
    )
    
    # Authentication
    auth: AuthConfig = Field(default_factory=AuthConfig, description="Authentication config")
    
    # Monitoring
    monitor: MonitorConfig = Field(default_factory=MonitorConfig, description="Monitoring config")
    
    # Audit
    audit: AuditConfig = Field(default_factory=AuditConfig, description="Audit config")
    
    # Rate limiting
    rate_limit_enabled: bool = Field(default=True, description="Enable rate limiting")
    rate_limit_requests: int = Field(default=100, description="Max requests per minute")
    rate_limit_period: int = Field(default=60, description="Rate limit period in seconds")
    
    model_config = {
        "env_prefix": "MCP_GATEWAY_",
        "env_nested_delimiter": "__",
        "case_sensitive": False
    }
    
    @classmethod
    def from_yaml(cls, path: str) -> "GatewayConfig":
        """Load configuration from YAML file"""
        with open(path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        return cls(**data)
    
    @classmethod
    def from_json(cls, path: str) -> "GatewayConfig":
        """Load configuration from JSON file"""
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return cls(**data)
    
    def to_yaml(self, path: str) -> None:
        """Save configuration to YAML file"""
        with open(path, 'w', encoding='utf-8') as f:
            yaml.dump(self.model_dump(), f, default_flow_style=False, allow_unicode=True)
    
    def to_json(self, path: str) -> None:
        """Save configuration to JSON file"""
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(self.model_dump(), f, indent=2, ensure_ascii=False)


def load_config(config_path: Optional[str] = None) -> GatewayConfig:
    """
    Load configuration from file or environment variables.
    
    Priority:
    1. Explicit config_path
    2. MCP_GATEWAY_CONFIG environment variable
    3. Default locations (./config.yaml, ./config.json)
    4. Environment variables only
    """
    if config_path:
        path = Path(config_path)
        if path.suffix in ['.yaml', '.yml']:
            return GatewayConfig.from_yaml(str(path))
        elif path.suffix == '.json':
            return GatewayConfig.from_json(str(path))
        else:
            raise ValueError(f"Unsupported config file format: {path.suffix}")
    
    # Check environment variable
    env_config = os.getenv("MCP_GATEWAY_CONFIG")
    if env_config:
        return load_config(env_config)
    
    # Check default locations
    for default_path in ['config.yaml', 'config.yml', 'config.json']:
        if Path(default_path).exists():
            return load_config(default_path)
    
    # Fall back to environment variables and defaults
    return GatewayConfig()
