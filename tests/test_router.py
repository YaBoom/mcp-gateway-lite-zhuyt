"""Router tests"""
import pytest
from mcp_gateway_lite.router import RouterManager, MCPServerConfig

def test_router_init():
    """Test router initialization"""
    router = RouterManager()
    assert router.servers == {}
    assert isinstance(router.server_health, dict)
