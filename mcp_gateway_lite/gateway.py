"""
MCP Gateway Core Implementation
================================

Main gateway server that orchestrates all components.
"""

import asyncio
import time
from typing import Dict, List, Optional, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Depends, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import uvicorn
from prometheus_client import make_asgi_app

from mcp_gateway_lite.config import GatewayConfig, load_config
from mcp_gateway_lite.auth import AuthManager, User, Permission, get_auth_manager
from mcp_gateway_lite.router import RouterManager, MCPRequest, MCPResponse, RouteInfo
from mcp_gateway_lite.monitor import Monitor
from mcp_gateway_lite.audit import AuditLogger, AuditEntry


class GatewayStatus(BaseModel):
    """Gateway status response"""
    status: str = "running"
    version: str = "0.1.0"
    uptime_seconds: float
    servers_registered: int
    servers_healthy: int
    config: Dict[str, Any]


class MCPGateway:
    """
    MCP Gateway Lite - Main Gateway Server
    
    Features:
    - FastAPI-based HTTP server
    - MCP protocol support
    - Authentication & Authorization
    - Monitoring & Metrics
    - Audit Logging
    - Rate Limiting
    """
    
    def __init__(self, config: Optional[GatewayConfig] = None):
        self.config = config or load_config()
        self.start_time = time.time()
        
        # Initialize components
        self.auth_manager = AuthManager(self.config.auth)
        self.router = RouterManager()
        self.monitor = Monitor(self.config.monitor)
        self.audit_logger = AuditLogger(self.config.audit)
        
        # FastAPI app
        self.app: Optional[FastAPI] = None
        self._setup_app()
    
    def _setup_app(self):
        """Setup FastAPI application"""
        
        @asynccontextmanager
        async def lifespan(app: FastAPI):
            # Startup
            await self.startup()
            yield
            # Shutdown
            await self.shutdown()
        
        self.app = FastAPI(
            title="MCP Gateway Lite",
            description="Lightweight MCP Server Gateway for Enterprise",
            version="0.1.0",
            lifespan=lifespan
        )
        
        # CORS middleware
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        
        # Setup routes
        self._setup_routes()
        
        # Mount Prometheus metrics
        metrics_app = make_asgi_app()
        self.app.mount("/metrics", metrics_app)
    
    def _setup_routes(self):
        """Setup API routes"""
        
        @self.app.get("/", response_model=GatewayStatus)
        async def get_status():
            """Get gateway status"""
            stats = self.router.get_route_stats()
            return GatewayStatus(
                uptime_seconds=time.time() - self.start_time,
                servers_registered=stats["total_servers"],
                servers_healthy=stats["healthy_servers"],
                config={
                    "auth_enabled": self.config.auth.enabled,
                    "monitoring_enabled": self.config.monitor.enabled,
                    "audit_enabled": self.config.audit.enabled
                }
            )
        
        @self.app.get("/health")
        async def health_check():
            """Health check endpoint"""
            return {"status": "healthy", "timestamp": time.time()}
        
        @self.app.post("/servers/{server_name}/tools/{tool_name}")
        async def call_tool(
            server_name: str,
            tool_name: str,
            request: MCPRequest,
            user: User = Depends(self.auth_manager.authenticate)
        ):
            """Call a tool on an MCP server"""
            # Check permission
            self.auth_manager.require_permission(user, Permission.WRITE)
            
            # Route request
            start_time = time.time()
            try:
                response, route_info = await self.router.route_request(server_name, request)
                
                # Track metrics
                latency = time.time() - start_time
                await self.monitor.track_request(
                    server=server_name,
                    method=tool_name,
                    status="success" if not response.error else "error",
                    latency=latency
                )
                
                # Log audit
                if self.config.audit.enabled:
                    await self.audit_logger.log(AuditEntry(
                        user_id=user.user_id,
                        server_name=server_name,
                        action="call_tool",
                        method=tool_name,
                        request_data=request.model_dump() if self.config.audit.log_requests else None,
                        response_status="success" if not response.error else "error",
                        response_data=response.model_dump() if self.config.audit.log_responses else None,
                        latency_ms=latency * 1000,
                        metadata={"route_info": route_info.model_dump()}
                    ))
                
                return response.model_dump()
                
            except Exception as e:
                # Track error
                latency = time.time() - start_time
                await self.monitor.track_error(server_name, "routing_error", str(e))
                
                # Log audit error
                if self.config.audit.enabled:
                    await self.audit_logger.log(AuditEntry(
                        user_id=user.user_id,
                        server_name=server_name,
                        action="call_tool",
                        method=tool_name,
                        error=str(e),
                        latency_ms=latency * 1000
                    ))
                
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/servers")
        async def list_servers(user: User = Depends(self.auth_manager.authenticate)):
            """List all registered servers"""
            self.auth_manager.require_permission(user, Permission.READ)
            return {
                "servers": [
                    {
                        "name": name,
                        "url": config.url,
                        "transport": config.transport,
                        "enabled": config.enabled,
                        "healthy": self.router.server_health.get(name, False)
                    }
                    for name, config in self.router.servers.items()
                ]
            }
        
        @self.app.post("/servers")
        async def register_server(
            config: Dict[str, Any],
            user: User = Depends(self.auth_manager.authenticate)
        ):
            """Register a new MCP server"""
            self.auth_manager.require_permission(user, Permission.ADMIN)
            
            server_config = MCPServerConfig(**config)
            self.router.register_server(server_config)
            
            # Log audit
            if self.config.audit.enabled:
                await self.audit_logger.log(AuditEntry(
                    user_id=user.user_id,
                    server_name=server_config.name,
                    action="register_server",
                    metadata={"config": config}
                ))
            
            return {"status": "registered", "server": server_config.name}
        
        @self.app.delete("/servers/{server_name}")
        async def unregister_server(
            server_name: str,
            user: User = Depends(self.auth_manager.authenticate)
        ):
            """Unregister an MCP server"""
            self.auth_manager.require_permission(user, Permission.ADMIN)
            
            if self.router.unregister_server(server_name):
                # Log audit
                if self.config.audit.enabled:
                    await self.audit_logger.log(AuditEntry(
                        user_id=user.user_id,
                        server_name=server_name,
                        action="unregister_server"
                    ))
                
                return {"status": "unregistered"}
            else:
                raise HTTPException(status_code=404, detail="Server not found")
        
        @self.app.get("/servers/{server_name}/health")
        async def check_server_health(
            server_name: str,
            user: User = Depends(self.auth_manager.authenticate)
        ):
            """Check health of a specific server"""
            self.auth_manager.require_permission(user, Permission.READ)
            
            healthy = await self.router.health_check(server_name)
            self.monitor.set_server_health(server_name, healthy)
            
            return {
                "server": server_name,
                "healthy": healthy,
                "timestamp": time.time()
            }
        
        @self.app.post("/auth/token")
        async def create_token(
            user_id: str,
            permissions: List[str],
            user: User = Depends(self.auth_manager.authenticate)
        ):
            """Create a new JWT token (admin only)"""
            self.auth_manager.require_permission(user, Permission.ADMIN)
            
            token = self.auth_manager.create_access_token(user_id, permissions)
            return {"access_token": token, "token_type": "bearer"}
        
        @self.app.get("/audit/logs")
        async def query_audit_logs(
            user: User = Depends(self.auth_manager.authenticate),
            server_name: Optional[str] = None,
            limit: int = 100
        ):
            """Query audit logs (admin only)"""
            self.auth_manager.require_permission(user, Permission.ADMIN)
            
            logs = await self.audit_logger.query(
                server_name=server_name,
                limit=limit
            )
            
            return {"logs": [log.model_dump() for log in logs]}
    
    async def startup(self):
        """Initialize gateway components"""
        # Initialize audit logger
        await self.audit_logger.initialize()
        
        # Register servers from config
        for name, server_config in self.config.servers.items():
            self.router.register_server(server_config)
        
        print(f"🚀 MCP Gateway Lite started on {self.config.host}:{self.config.port}")
        print(f"📊 Monitoring: {'enabled' if self.config.monitor.enabled else 'disabled'}")
        print(f"🔐 Authentication: {'enabled' if self.config.auth.enabled else 'disabled'}")
        print(f"📝 Audit logging: {'enabled' if self.config.audit.enabled else 'disabled'}")
    
    async def shutdown(self):
        """Cleanup gateway components"""
        # Close router connections
        async with self.router:
            pass
        
        print("👋 MCP Gateway Lite shutdown complete")
    
    def run(self):
        """Run the gateway server"""
        uvicorn.run(
            self.app,
            host=self.config.host,
            port=self.config.port,
            debug=self.config.debug
        )


def create_gateway(config_path: Optional[str] = None) -> MCPGateway:
    """Create gateway instance from configuration"""
    config = load_config(config_path)
    return MCPGateway(config)
