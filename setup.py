"""
MCP Gateway Lite - Setup Configuration
======================================

Lightweight MCP Server Gateway for Enterprise
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="mcp-gateway-lite",
    version="0.1.0",
    author="Jack Zhu",
    author_email="15007105273@163.com",
    description="Lightweight MCP Server Gateway for Enterprise - 轻量级MCP服务器网关",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/YaBoom/mcp-gateway-lite-zhuyt",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
    ],
    python_requires=">=3.10",
    install_requires=[
        "fastapi>=0.115.0",
        "uvicorn[standard]>=0.34.0",
        "pydantic>=2.10.0",
        "pydantic-settings>=2.8.0",
        "mcp>=1.6.0",
        "httpx>=0.28.0",
        "websockets>=15.0",
        "python-jose[cryptography]>=3.3.0",
        "passlib[bcrypt]>=1.7.4",
        "python-multipart>=0.0.20",
        "prometheus-client>=0.21.0",
        "structlog>=25.1.0",
        "aiosqlite>=0.21.0",
        "pyyaml>=6.0.2",
    ],
    extras_require={
        "dev": [
            "pytest>=8.3.0",
            "pytest-asyncio>=0.25.0",
            "pytest-cov>=6.0.0",
            "black>=25.1.0",
            "flake8>=7.1.0",
            "mypy>=1.15.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "mcp-gateway=mcp_gateway_lite.gateway:main",
        ],
    },
    keywords="mcp model-context-protocol ai agent gateway enterprise",
)
