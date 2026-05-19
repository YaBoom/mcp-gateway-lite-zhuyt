"""Authentication tests"""
import pytest
from mcp_gateway_lite.auth import AuthManager, AuthConfig, Permission

def test_auth_config():
    """Test auth configuration"""
    config = AuthConfig(enabled=True, jwt_secret="test")
    assert config.enabled is True
    assert config.jwt_secret == "test"

def test_auth_manager_init():
    """Test auth manager initialization"""
    config = AuthConfig(enabled=True)
    manager = AuthManager(config)
    assert manager.config.enabled is True
