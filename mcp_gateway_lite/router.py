"""
Router and Request Routing Module
==================================

Manages MCP server routing, load balancing, and request forwarding.
"""

import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime
import json
import httpx
from pydantic import BaseModel, Field

from mcp_gateway_lite.config import MCPServerConfig


class RouteInfo(BaseModel):
    """Information about a routed request"""
    server_name: str
    server_url: str
    timestamp: datetime = Field(default_factory=datetime.now)
    latency_ms: Optional[float] = None
    success: bool = True
    error: Optional[str] = None


class MCPRequest(BaseModel):
    """MCP protocol request"""
    jsonrpc: str = "2.0"
    method: str
    params: Optional[Dict[str, Any]] = None
    id: Optional[str] = None


class MCPResponse(BaseModel):
    """MCP protocol response"""
    jsonrpc: str = "2.0"
    result: Optional[Any] = None
    error: Optional[Dict[str, Any]] = None
    id: Optional[str] = None


class RouterManager:
    """
    MCP Server Router Manager
    
    Features:
    - Server registration and discovery
    - Request routing and forwarding
    - Health checking
    - Load balancing (round-robin)
    """
    
    def __init__(self):
        self.servers: Dict[str, MCPServerConfig] = {}
        self.server_health: Dict[str, bool] = {}
        self.round_robin_index: Dict[str, int] = {}
        self._http_client: Optional[httpx.AsyncClient] = None
    
    async def __aenter__(self):
        """Initialize async resources"""
        self._http_client = httpx.AsyncClient(timeout=30.0)
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Cleanup async resources"""
        if self._http_client:
            await self._http_client.aclose()
    
    def register_server(self, config: MCPServerConfig) -> None:
        """Register an MCP server"""
        self.servers[config.name] = config
        self.server_health[config.name] = True
        self.round_robin_index[config.name] = 0
    
    def unregister_server(self, server_name: str) -> bool:
        """Unregister an MCP server"""
        if server_name in self.servers:
            del self.servers[server_name]
            del self.server_health[server_name]
            if server_name in self.round_robin_index:
                del self.round_robin_index[server_name]
            return True
        return False
    
    def get_server(self, server_name: str) -> Optional[MCPServerConfig]:
        """Get server configuration by name"""
        return self.servers.get(server_name)
    
    def list_servers(self) -> List[str]:
        """List all registered server names"""
        return list(self.servers.keys())
    
    def list_enabled_servers(self) -> List[str]:
        """List all enabled and healthy servers"""
        return [
            name for name, config in self.servers.items()
            if config.enabled and self.server_health.get(name, False)
        ]
    
    async def health_check(self, server_name: str) -> bool:
        """Check health of a specific server"""
        server = self.servers.get(server_name)
        if not server:
            return False
        
        try:
            if server.transport == "http":
                # Send a simple MCP list tools request
                response = await self._http_client.get(
                    f"{server.url}/health",
                    timeout=5.0
                )
                healthy = response.status_code == 200
            else:
                # For stdio/sse, assume healthy if configured
                healthy = True
            
            self.server_health[server_name] = healthy
            return healthy
        except Exception:
            self.server_health[server_name] = False
            return False
    
    async def health_check_all(self) -> Dict[str, bool]:
        """Check health of all servers"""
        tasks = [self.health_check(name) for name in self.servers.keys()]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        return {
            name: result if isinstance(result, bool) else False
            for name, result in zip(self.servers.keys(), results)
        }
    
    async def route_request(
        self, 
        server_name: str, 
        request: MCPRequest
    ) -> tuple[MCPResponse, RouteInfo]:
        """
        Route a request to a specific MCP server.
        
        Returns:
            tuple: (MCPResponse, RouteInfo)
        """
        server = self.servers.get(server_name)
        if not server:
            raise ValueError(f"Server '{server_name}' not found")
        
        if not server.enabled:
            raise ValueError(f"Server '{server_name}' is disabled")
        
        start_time = datetime.now()
        route_info = RouteInfo(
            server_name=server_name,
            server_url=server.url
        )
        
        try:
            if server.transport == "http":
                response = await self._route_http(server, request)
            elif server.transport == "stdio":
                response = await self._route_stdio(server, request)
            elif server.transport == "sse":
                response = await self._route_sse(server, request)
            else:
                raise ValueError(f"Unsupported transport: {server.transport}")
            
            route_info.success = True
            route_info.latency_ms = (datetime.now() - start_time).total_seconds() * 1000
            return response, route_info
            
        except Exception as e:
            route_info.success = False
            route_info.error = str(e)
            route_info.latency_ms = (datetime.now() - start_time).total_seconds() * 1000
            
            # Return error response
            error_response = MCPResponse(
                error={
                    "code": -32603,
                    "message": "Internal error",
                    "data": str(e)
                },
                id=request.id
            )
            return error_response, route_info
    
    async def _route_http(
        self, 
        server: MCPServerConfig, 
        request: MCPRequest
    ) -> MCPResponse:
        """Route request via HTTP transport"""
        headers = server.headers or {}
        headers["Content-Type"] = "application/json"
        
        response = await self._http_client.post(
            server.url,
            json=request.model_dump(),
            headers=headers,
            timeout=server.timeout
        )
        
        response.raise_for_status()
        return MCPResponse(**response.json())
    
    async def _route_stdio(
        self, 
        server: MCPServerConfig, 
        request: MCPRequest
    ) -> MCPResponse:
        """Route request via stdio transport (placeholder)"""
        # stdio transport requires process management
        # This is a simplified implementation
        raise NotImplementedError("Stdio transport not yet implemented")
    
    async def _route_sse(
        self, 
        server: MCPServerConfig, 
        request: MCPRequest
    ) -> MCPResponse:
        """Route request via SSE transport (placeholder)"""
        # SSE transport requires persistent connection management
        # This is a simplified implementation
        raise NotImplementedError("SSE transport not yet implemented")
    
    def get_route_stats(self) -> Dict[str, Any]:
        """Get routing statistics"""
        return {
            "total_servers": len(self.servers),
            "healthy_servers": sum(1 for h in self.server_health.values() if h),
            "enabled_servers": sum(1 for s in self.servers.values() if s.enabled),
            "servers": {
                name: {
                    "enabled": config.enabled,
                    "healthy": self.server_health.get(name, False),
                    "transport": config.transport
                }
                for name, config in self.servers.items()
            }
        }
