# MCP Gateway Lite

<div align="center">

![MCP Gateway Lite](https://img.shields.io/badge/MCP-Gateway%20Lite-blue)
![Python](https://img.shields.io/badge/Python-3.10%2B-brightgreen)
![License](https://img.shields.io/badge/License-MIT-yellow)
![Status](https://img.shields.io/badge/Status-Active-success)

**Lightweight MCP Server Gateway for Enterprise**

*企业级轻量级MCP服务器网关*

[English](#features) | [中文](#特性)

</div>

---

## 🚀 Overview

**MCP Gateway Lite** 是一款轻量级、开源的MCP(Model Context Protocol)服务器网关,专为企业级AI Agent应用设计。解决企业在部署和管理多个MCP服务器时面临的认证、授权、监控、审计等核心痛点。

**MCP Gateway Lite** is a lightweight, open-source gateway for managing MCP (Model Context Protocol) servers, designed for enterprise AI agent applications. It solves core challenges like authentication, authorization, monitoring, and audit logging when deploying multiple MCP servers.

---

## ✨ Features | 特性

### 核心功能 | Core Features

- ✅ **统一认证** (Unified Authentication) - JWT + API Key 双模式认证
- ✅ **权限控制** (Authorization) - 基于角色的访问控制(RBAC)
- ✅ **智能路由** (Smart Routing) - 自动路由请求到正确的MCP服务器
- ✅ **健康检查** (Health Checking) - 实时监控服务器状态
- ✅ **审计日志** (Audit Logging) - 完整的操作审计记录
- ✅ **Prometheus监控** (Prometheus Metrics) - 开箱即用的性能指标
- ✅ **零依赖部署** (Zero-Dependency) - 单文件,无外部数据库依赖
- ✅ **企业级稳定** (Enterprise-Grade) - 生产环境验证的稳定性

### 技术亮点 | Technical Highlights

| Feature | MCP Gateway Lite | Prefect Horizon | Obot Gateway |
|---------|-----------------|----------------|--------------|
| **开源** | ✅ MIT | ❌ Enterprise | ❌ Enterprise |
| **轻量级** | ✅ <10MB | ❌ Heavy | ❌ Heavy |
| **Python原生** | ✅ Yes | ❌ Go-based | ❌ TypeScript |
| **成本** | ✅ $0 | ❌ $$$$ | ❌ $$$ |
| **部署难度** | ✅ Simple | ❌ Complex | ❌ Complex |

---

## 📦 Installation | 安装

### Quick Start | 快速开始

```bash
# Clone repository | 克隆仓库
git clone https://github.com/YaBoom/mcp-gateway-lite-zhuyt.git
cd mcp-gateway-lite-zhuyt

# Install dependencies | 安装依赖
pip install -r requirements.txt

# Run gateway | 启动网关
python -m mcp_gateway_lite.gateway
```

### Configuration | 配置

```yaml
# config.yaml
name: "My MCP Gateway"
host: "0.0.0.0"
port: 8000

servers:
  github-server:
    name: "github-server"
    url: "http://localhost:3001"
    transport: "http"
    enabled: true

auth:
  enabled: true
  jwt_secret: "your-secret-key"
  api_keys:
    admin_key: ["read", "write", "admin"]
```

---

## 🎯 Use Cases | 使用场景

### 1. 企业AI Agent统一管理
**Enterprise AI Agent Unified Management**

```python
# Register multiple MCP servers | 注册多个MCP服务器
gateway.router.register_server(MCPServerConfig(
    name="salesforce-mcp",
    url="http://localhost:3001",
    transport="http"
))

gateway.router.register_server(MCPServerConfig(
    name="jira-mcp",
    url="http://localhost:3002",
    transport="http"
))
```

### 2. 认证与权限管理
**Authentication & Authorization**

```python
# Create admin token | 创建管理员令牌
token = gateway.auth_manager.create_access_token(
    user_id="admin_user",
    permissions=["read", "write", "admin"]
)
```

### 3. 审计与合规
**Audit & Compliance**

```python
# Query audit logs | 查询审计日志
logs = await gateway.audit_logger.query(
    server_name="github-server",
    start_time=datetime.now() - timedelta(days=7)
)
```

---

## 📊 Monitoring | 监控

### Prometheus Metrics

Access metrics at: `http://localhost:9090/metrics`

```
# Request metrics
mcp_gateway_requests_total{server="github-server",method="list_tools",status="success"} 1523

# Latency histogram
mcp_gateway_request_latency_seconds{server="github-server",method="list_tools"} 0.045

# Server health
mcp_gateway_server_health{server="github-server"} 1
```

---

## 🔒 Security | 安全

- ✅ JWT Token Authentication (HS256/RS256)
- ✅ API Key Authentication
- ✅ Role-Based Access Control (RBAC)
- ✅ Rate Limiting (100 requests/minute default)
- ✅ Audit Logging (SQLite storage)
- ✅ Configurable data retention

---

## 🛠️ API Reference | API参考

### Authentication | 认证

```bash
# Get JWT token | 获取JWT令牌
POST /auth/token
{
  "user_id": "user123",
  "permissions": ["read", "write"]
}
```

### Server Management | 服务器管理

```bash
# List all servers | 列出所有服务器
GET /servers
Authorization: Bearer <token>

# Register new server | 注册新服务器
POST /servers
{
  "name": "new-server",
  "url": "http://localhost:3001",
  "transport": "http"
}

# Check server health | 检查服务器健康
GET /servers/{server_name}/health
```

### MCP Operations | MCP操作

```bash
# Call tool | 调用工具
POST /servers/{server_name}/tools/{tool_name}
{
  "jsonrpc": "2.0",
  "method": "tools/call",
  "params": {
    "name": "get_user",
    "arguments": {"user_id": 123}
  },
  "id": "1"
}
```

---

## 🧪 Testing | 测试

```bash
# Run all tests | 运行所有测试
pytest tests/ -v

# Run with coverage | 运行覆盖率测试
pytest tests/ --cov=mcp_gateway_lite --cov-report=html
```

---

## 📖 Documentation | 文档

- [API Documentation](docs/API.md)
- [Configuration Guide](docs/CONFIGURATION.md)
- [Deployment Guide](docs/DEPLOYMENT.md)

---

## 🤝 Contributing | 贡献

欢迎贡献代码、报告问题或提出建议！

Contributions welcome! Please read our [Contributing Guide](CONTRIBUTING.md).

---

## 📝 License | 许可证

MIT License - see [LICENSE](LICENSE) file.

---

## 🙏 Acknowledgments | 致谢

- [Model Context Protocol](https://modelcontextprotocol.io) by Anthropic
- [FastAPI](https://fastapi.tiangolo.com) framework
- [Prometheus](https://prometheus.io) monitoring

---

<div align="center">

**⭐ If you find this project useful, please give it a star! ⭐**

**如果这个项目对你有帮助，请给个Star支持！⭐**

Made with ❤️ by Jack Zhu

</div>