"""
Audit Logging Module
====================

Provides comprehensive audit logging for compliance and debugging.
"""

import asyncio
import aiosqlite
import json
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from pathlib import Path
from pydantic import BaseModel, Field
import structlog

from mcp_gateway_lite.config import AuditConfig


class AuditEntry(BaseModel):
    """Audit log entry"""
    id: Optional[int] = None
    timestamp: datetime = Field(default_factory=datetime.now)
    user_id: str
    server_name: str
    action: str
    method: Optional[str] = None
    request_data: Optional[Dict[str, Any]] = None
    response_status: Optional[str] = None
    response_data: Optional[Dict[str, Any]] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    latency_ms: Optional[float] = None
    error: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class AuditLogger:
    """
    Audit Logger Manager
    
    Features:
    - SQLite storage (async)
    - Configurable retention
    - Query and export capabilities
    - GDPR-compliant data management
    """
    
    def __init__(self, config: AuditConfig):
        self.config = config
        self.logger = structlog.get_logger("audit")
        self._db: Optional[aiosqlite.Connection] = None
    
    async def initialize(self):
        """Initialize the audit database"""
        if not self.config.enabled:
            return
        
        if self.config.storage == "sqlite":
            await self._init_sqlite()
    
    async def _init_sqlite(self):
        """Initialize SQLite database"""
        db_path = Path(self.config.database_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        
        self._db = await aiosqlite.connect(str(db_path))
        
        # Create table
        await self._db.execute("""
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                user_id TEXT NOT NULL,
                server_name TEXT NOT NULL,
                action TEXT NOT NULL,
                method TEXT,
                request_data TEXT,
                response_status TEXT,
                response_data TEXT,
                ip_address TEXT,
                user_agent TEXT,
                latency_ms REAL,
                error TEXT,
                metadata TEXT
            )
        """)
        
        # Create indexes
        await self._db.execute("""
            CREATE INDEX IF NOT EXISTS idx_timestamp ON audit_logs(timestamp)
        """)
        await self._db.execute("""
            CREATE INDEX IF NOT EXISTS idx_user_id ON audit_logs(user_id)
        """)
        await self._db.execute("""
            CREATE INDEX IF NOT EXISTS idx_server_name ON audit_logs(server_name)
        """)
        
        await self._db.commit()
    
    async def log(self, entry: AuditEntry) -> int:
        """Log an audit entry"""
        if not self.config.enabled:
            return 0
        
        # Log to structured logger
        self.logger.info(
            "audit_log",
            user_id=entry.user_id,
            server_name=entry.server_name,
            action=entry.action,
            method=entry.method,
            latency_ms=entry.latency_ms
        )
        
        # Store to database
        if self.config.storage == "sqlite" and self._db:
            cursor = await self._db.execute(
                """
                INSERT INTO audit_logs (
                    timestamp, user_id, server_name, action, method,
                    request_data, response_status, response_data,
                    ip_address, user_agent, latency_ms, error, metadata
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    entry.timestamp.isoformat(),
                    entry.user_id,
                    entry.server_name,
                    entry.action,
                    entry.method,
                    json.dumps(entry.request_data) if entry.request_data else None,
                    entry.response_status,
                    json.dumps(entry.response_data) if entry.response_data else None,
                    entry.ip_address,
                    entry.user_agent,
                    entry.latency_ms,
                    entry.error,
                    json.dumps(entry.metadata) if entry.metadata else None
                )
            )
            await self._db.commit()
            return cursor.lastrowid
        
        return 0
    
    async def query(
        self,
        user_id: Optional[str] = None,
        server_name: Optional[str] = None,
        action: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[AuditEntry]:
        """Query audit logs with filters"""
        if not self._db:
            return []
        
        conditions = []
        params = []
        
        if user_id:
            conditions.append("user_id = ?")
            params.append(user_id)
        
        if server_name:
            conditions.append("server_name = ?")
            params.append(server_name)
        
        if action:
            conditions.append("action = ?")
            params.append(action)
        
        if start_time:
            conditions.append("timestamp >= ?")
            params.append(start_time.isoformat())
        
        if end_time:
            conditions.append("timestamp <= ?")
            params.append(end_time.isoformat())
        
        where_clause = " AND ".join(conditions) if conditions else "1=1"
        query = f"""
            SELECT * FROM audit_logs 
            WHERE {where_clause}
            ORDER BY timestamp DESC
            LIMIT ? OFFSET ?
        """
        params.extend([limit, offset])
        
        cursor = await self._db.execute(query, params)
        rows = await cursor.fetchall()
        
        entries = []
        for row in rows:
            entry = AuditEntry(
                id=row[0],
                timestamp=datetime.fromisoformat(row[1]),
                user_id=row[2],
                server_name=row[3],
                action=row[4],
                method=row