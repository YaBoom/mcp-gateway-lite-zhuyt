"""
Basic Gateway Usage Example
===========================

Shows how to create and configure a simple MCP gateway.
"""

import asyncio
from mcp_gateway_lite import MCPGateway, GatewayConfig, MCPServerConfig
from mcp_gateway_lite.config import AuthConfig, MonitorConfig, AuditConfig


async def main():
    """Create and run a basic gateway"""
    
    # Create configuration
    config = GatewayConfig(
        name="My MCP Gateway",
        host="0.0.0.0",
        port=8000,
        
        # Configure MCP servers
        servers={
            "github-server": MCPServerConfig(
                name="github-server",
                url="http://localhost:3001",
                transport="http",
                enabled=True,
                timeout=30
            ),
            "slack-server": MCPServerConfig(
                name="slack-server",
                url="http://localhost:3002",
                transport="http",
                enabled=True,
                timeout=30
            )
        },
        
        # Authentication settings
        auth=AuthConfig(
            enabled=True,
            jwt_secret="your-secret-key-change-in-production",
            access_token_expire_minutes=60
        ),
        
        # Monitoring settings
        monitor=MonitorConfig(
            enabled=True,
            metrics_port=9090,
            log_level="INFO"
        ),
        
        # Audit logging settings
        audit=AuditConfig(
            enabled=True,
            storage="sqlite",
            database_path="audit.db",
            retention_days=90
        )
    )
    
    # Create gateway
    gateway = MCPGateway(config)
    
    print(f"Gateway '{gateway.config.name}' configured successfully")
    print(f"Registered servers: {gateway.router.list_servers()}")
    
    # Run gateway
    gateway.run()


if __name__ == "__main__":
    asyncio.run(main())
