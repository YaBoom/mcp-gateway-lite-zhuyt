"""
Test Suite for MCP Gateway Lite
===============================

Comprehensive tests for all gateway components.
"""

import pytest
import asyncio
from datetime import datetime, timedelta

from mcp_gateway_lite.config import (
    GatewayConfig, 
    MCPServerConfig, 
    AuthConfig,
    MonitorConfig,
    AuditConfig
)
from mcp_gateway_lite.auth import AuthManager, Permission, User
from mcp_gateway_lite.router import RouterManager, MCPRequest, MCPResponse
from mcp_gateway_lite.monitor import Monitor
from mcp_gateway_lite.audit import AuditLogger, AuditEntry


# Configuration Tests
class TestConfig:
    """Test configuration loading and validation"""
    
    def test_default_config(self):
        """Test default configuration values"""
        config = GatewayConfig()
        
        assert config.name == "MCP Gateway Lite"
        assert config.host == "0.0.0.0"
        assert config.port == 8000
        assert not config.debug
    
    def test_server_config_validation(self):
        """Test MCP server configuration validation"""
        # Valid config
        server_config = MCPServerConfig(
            name="test-server",
            url="http://localhost:3000",
            transport="http"
        )
        assert server_config.name == "test-server"
        assert server_config.transport == "http"
        
        # Invalid transport
        with pytest.raises(ValueError):
            MCPServerConfig(
                name="test",
                url="http://localhost",
                transport="invalid"
            )
    
    def test_config_from_dict(self):
        """Test configuration from dictionary"""
        config_dict = {
            "name": "Test Gateway",
            "port": 9000,
            "auth": {"enabled": False}
        }
        config = GatewayConfig(**config_dict)
        
        assert config.name == "Test Gateway"
        assert config.port == 9000
        assert not config.auth.enabled


# Authentication Tests
class TestAuth:
    """Test authentication and authorization"""
    
    def test_auth_manager_init(self):
        """Test auth manager initialization"""
        auth_config = AuthConfig(enabled=True)
        auth_manager = AuthManager(auth_config)
        
        assert auth_manager.config.enabled is True
    
    def test_create_access_token(self):
        """Test JWT token creation"""
        auth_config = AuthConfig(enabled=True, jwt_secret="test-secret-key")
        auth_manager = AuthManager(auth_config)
        
        token = auth_manager.create_access_token(
            user_id="test_user",
            permissions=["read", "write"]
        )
        
        assert token is not None
        assert isinstance(token, str)
    
    def test_decode_token(self):
        """Test JWT token decoding"""
        auth_config = AuthConfig(enabled=True, jwt_secret="test-secret-key")
        auth_manager = AuthManager(auth_config)
        
        token = auth_manager.create_access_token(
            user_id="test_user",
            permissions=["read", "write"]
        )
        
        token_data = auth_manager.decode_token(token)
        
        assert token_data is not None
        assert token_data.sub == "test_user"
        assert "read" in token_data.permissions
    
    def test_password_hashing(self):
        """Test password hashing and verification"""
        auth_config = AuthConfig(enabled=True)
        auth_manager = AuthManager(auth_config)
        
        password = "test_password_123"
        hashed = auth_manager.hash_password(password)
        
        assert auth_manager.verify_password(password, hashed)
        assert not auth_manager.verify_password("wrong_password", hashed)
    
    def test_permission_check(self):
        """Test permission checking"""
        user = User(
            user_id="test",
            username="test",
            permissions=["read", "write"]
        )
        
        auth_config = AuthConfig(enabled=True)
        auth_manager = AuthManager(auth_config)
        
        assert auth_manager.check_permission(user, Permission.READ)
        assert auth_manager.check_permission(user, Permission.WRITE)
        assert not auth_manager.check_permission(user, Permission.ADMIN)
    
    def test_disabled_auth(self):
        """Test authentication when disabled"""
        auth_config = AuthConfig(enabled=False)
        auth_manager = AuthManager(auth_config)
        
        # Should allow anonymous user
        assert not auth_manager.config.enabled


# Router Tests
class TestRouter:
    """Test request routing"""
    
    def test_register_server(self):
        """Test server registration"""
        router = RouterManager()
        
        server_config = MCPServerConfig(
            name="test-server",
            url="http://localhost:3000",
            transport="http"
        )
        
        router.register_server(server_config)
        
        assert "test-server" in router.servers
        assert router.servers["test-server"].url == "http://localhost:3000"
    
    def test_unregister_server(self):
        """Test server unregistration"""
        router = RouterManager()
        
        server_config = MCPServerConfig(
            name="test-server",
            url="http://localhost:3000",
            transport="http"
        )
        
        router.register_server(server_config)
        assert "test-server" in router.servers
        
        result = router.unregister_server("test-server")
        assert result is True
        assert "test-server" not in router.servers
    
    def test_get_server(self):
        """Test getting server configuration"""
        router = RouterManager()
        
        server_config = MCPServerConfig(
            name="test-server",
            url="http://localhost:3000",
            transport="http"
        )
        
        router.register_server(server_config)
        
        server = router.get_server("test-server")
        assert server is not None
        assert server.url == "http://localhost:3000"
        
        server = router.get_server("non-existent")
        assert server is None
    
    def test_list_servers(self):
        """Test listing servers"""
        router = RouterManager()
        
        server1 = MCPServerConfig(name="server1", url="http://localhost:3001")
        server2 = MCPServerConfig(name="server2", url="http://localhost:3002")
        
        router.register_server(server1)
        router.register_server(server2)
        
        servers = router.list_servers()
        assert len(servers) == 2
        assert "server1" in servers
        assert "server2" in servers
    
    @pytest.mark.asyncio
    async def test_route_request(self):
        """Test request routing (mock test)"""
        router = RouterManager()
        
        # Note: This would need a real server for full testing
        # Here we test the structure only
        
        server_config = MCPServerConfig(
            name="test-server",
            url="http://localhost:3000",
            transport="http",
            enabled=True
        )
        
        router.register_server(server_config)
        
        request = MCPRequest(
            method="tools/list",
            params={}
        )
        
        # Would need mock server for actual testing
        # For now, verify the request structure
        assert request.jsonrpc == "2.0"
        assert request.method == "tools/list"


# Monitor Tests
class TestMonitor:
    """Test monitoring functionality"""
    
    @pytest.mark.asyncio
    async def test_track_request(self):
        """Test request tracking"""
        monitor_config = MonitorConfig(enabled=True)
        monitor = Monitor(monitor_config)
        
        await monitor.track_request(
            server="test-server",
            method="test-method",
            status="success",
            latency=0.05
        )
        
        # Should not raise any errors
    
    @pytest.mark.asyncio
    async def test_track_error(self):
        """Test error tracking"""
        monitor_config = MonitorConfig(enabled=True)
        monitor = Monitor(monitor_config)
        
        await monitor.track_error(
            server="test-server",
            error_type="connection_error",
            error_message="Failed to connect"
        )
        
        # Should not raise any errors
    
    def test_set_server_health(self):
        """Test server health tracking"""
        monitor_config = MonitorConfig(enabled=True)
        monitor = Monitor(monitor_config)
        
        monitor.set_server_health("test-server", True)
        monitor.set_server_health("test-server", False)
        
        # Should not raise any errors


# Audit Tests
class TestAudit:
    """Test audit logging"""
    
    @pytest.mark.asyncio
    async def test_audit_log(self):
        """Test audit entry logging"""
        audit_config = AuditConfig(enabled=True, storage="memory")
        audit_logger = AuditLogger(audit_config)
        
        entry = AuditEntry(
            user_id="test_user",
            server_name="test_server",
            action="test_action",
            method="test_method",
            latency_ms=100.0
        )
        
        # Initialize and log
        await audit_logger.initialize()
        log_id = await audit_logger.log(entry)
        
        # Should not raise errors
        assert log_id >= 0


# Integration Tests
class TestIntegration:
    """Integration tests for the complete gateway"""
    
    def test_gateway_creation(self):
        """Test gateway instantiation"""
        from mcp_gateway_lite.gateway import MCPGateway
        
        config = GatewayConfig(
            name="Test Gateway",
            port=9000,
            auth=AuthConfig(enabled=False),
            monitor=MonitorConfig(enabled=False),
            audit=AuditConfig(enabled=False)
        )
        
        gateway = MCPGateway(config)
        
        assert gateway.config.name == "Test Gateway"
        assert gateway.config.port == 9000
    
    def test_gateway_app_creation(self):
        """Test FastAPI app creation"""
        from mcp_gateway_lite.gateway import MCPGateway
        
        config = GatewayConfig(
            auth=AuthConfig(enabled=False),
            monitor=MonitorConfig(enabled=False),
            audit=AuditConfig(enabled=False)
        )
        
        gateway = MCPGateway(config)
        
        assert gateway.app is not None
        assert gateway.app.title == "MCP Gateway Lite"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
