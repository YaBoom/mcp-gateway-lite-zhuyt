"""
MCP Gateway Lite - Lightweight MCP Server Gateway for Enterprise
===============================================================

A lightweight, open-source gateway for managing MCP (Model Context Protocol) servers
with built-in authentication, authorization, monitoring, and audit logging.

Version: 0.1.0
Author: Jack Zhu
License: MIT
Repository: https://github.com/YaBoom/mcp-gateway-lite-zhuyt
"""

__version__ = "0.1.0"
__author__ = "Jack Zhu"
__email__ = "15007105273@163.com"

from mcp_gateway_lite.gateway import MCPGateway
from mcp_gateway_lite.config import GatewayConfig
from mcp_gateway_lite.auth import AuthManager
from mcp_gateway_lite.router import RouterManager
from mcp_gateway_lite.monitor import Monitor
from mcp_gateway_lite.audit import AuditLogger

__all__ = [
    "MCPGateway",
    "GatewayConfig",
    "AuthManager",
    "RouterManager",
    "Monitor",
    "AuditLogger",
    "__version__",
]
