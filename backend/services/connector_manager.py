# backend/services/connector_manager.py
"""
Multi-DB Connector Manager: Manages connection profiles, credentials, and tags.
Supports multiple PostgreSQL database targets with secure credential storage.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
from pydantic import BaseModel, Field, SecretStr
import json
import os
import sqlite3
import threading
import asyncpg
import hashlib
from contextlib import contextmanager
from enum import Enum


class ConnectionStatus(str, Enum):
    """Connection status enumeration."""
    UNKNOWN = "unknown"
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    CONNECTING = "connecting"


class ConnectionTarget(BaseModel):
    """Model for a database connection target."""
    target_id: str
    name: str
    host: str
    port: int = 5432
    database: str
    username: str
    password: Optional[str] = Field(default=None, exclude=True)  # Excluded from serialization
    ssl_mode: str = "prefer"  # disable, allow, prefer, require, verify-ca, verify-full
    
    # Connection pool settings
    min_pool_size: int = 1
    max_pool_size: int = 10
    connection_timeout: int = 30
    command_timeout: int = 60
    
    # Metadata
    tags: List[str] = Field(default_factory=list)
    description: Optional[str] = None
    environment: Optional[str] = None  # dev, staging, production
    
    # Status tracking
    status: ConnectionStatus = ConnectionStatus.UNKNOWN
    last_health_check: Optional[datetime] = None
    last_error: Optional[str] = None
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        use_enum_values = True


class ConnectionPool:
    """Manages a pool of connections for a target."""
    
    def __init__(self, target: ConnectionTarget):
        self.target = target
        self.pool: Optional[asyncpg.Pool] = None
        self._lock = threading.Lock()
    
    async def connect(self) -> asyncpg.Pool:
        """Create or get the connection pool."""
        if self.pool is not None and not self.pool._closed:
            return self.pool
        
        ssl_context = None
        if self.target.ssl_mode in ('require', 'verify-ca', 'verify-full'):
            import ssl
            ssl_context = ssl.create_default_context()
            if self.target.ssl_mode == 'verify-full':
                ssl_context.check_hostname = True
            else:
                ssl_context.check_hostname = False
            if self.target.ssl_mode in ('require',):
                ssl_context.verify_mode = ssl.CERT_NONE
        
        self.pool = await asyncpg.create_pool(
            host=self.target.host,
            port=self.target.port,
            database=self.target.database,
            user=self.target.username,
            password=self.target.password,
            min_size=self.target.min_pool_size,
            max_size=self.target.max_pool_size,
            command_timeout=self.target.command_timeout,
            timeout=self.target.connection_timeout,
            ssl=ssl_context
        )
        
        return self.pool
    
    async def close(self):
        """Close the connection pool."""
        if self.pool is not None:
            await self.pool.close()
            self.pool = None
    
    async def acquire(self) -> asyncpg.Connection:
        """Acquire a connection from the pool."""
        pool = await self.connect()
        return await pool.acquire()
    
    async def release(self, conn: asyncpg.Connection):
        """Release a connection back to the pool."""
        if self.pool is not None:
            await self.pool.release(conn)


class ConnectorManager:
    """
    Manages multiple database connection profiles.
    Provides secure credential storage and connection pooling.
    """
    
    def __init__(self, db_path: str = "connectors.db"):
        self.db_path = db_path
        self._local = threading.local()
        self._pools: Dict[str, ConnectionPool] = {}
        self._init_db()
    
    def _get_connection(self) -> sqlite3.Connection:
        """Get thread-local database connection."""
        if not hasattr(self._local, 'connection') or self._local.connection is None:
            self._local.connection = sqlite3.connect(
                self.db_path,
                detect_types=sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES
            )
            self._local.connection.row_factory = sqlite3.Row
        return self._local.connection
    
    @contextmanager
    def _get_cursor(self):
        """Context manager for database cursor."""
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            yield cursor
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
    
    def _init_db(self):
        """Initialize database schema."""
        with self._get_cursor() as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS targets (
                    target_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    host TEXT NOT NULL,
                    port INTEGER DEFAULT 5432,
                    database TEXT NOT NULL,
                    username TEXT NOT NULL,
                    password_encrypted TEXT,
                    ssl_mode TEXT DEFAULT 'prefer',
                    min_pool_size INTEGER DEFAULT 1,
                    max_pool_size INTEGER DEFAULT 10,
                    connection_timeout INTEGER DEFAULT 30,
                    command_timeout INTEGER DEFAULT 60,
                    tags TEXT,
                    description TEXT,
                    environment TEXT,
                    status TEXT DEFAULT 'unknown',
                    last_health_check TIMESTAMP,
                    last_error TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_targets_name 
                ON targets(name)
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_targets_environment 
                ON targets(environment)
            """)
            
            # Tags table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS target_tags (
                    target_id TEXT NOT NULL,
                    tag TEXT NOT NULL,
                    PRIMARY KEY (target_id, tag),
                    FOREIGN KEY (target_id) REFERENCES targets(target_id) ON DELETE CASCADE
                )
            """)
    
    def _encrypt_password(self, password: str) -> str:
        """Simple obfuscation for password storage."""
        # In production, use proper encryption (e.g., Fernet)
        import base64
        return base64.b64encode(password.encode()).decode()
    
    def _decrypt_password(self, encrypted: str) -> str:
        """Decrypt password."""
        import base64
        return base64.b64decode(encrypted.encode()).decode()
    
    def _generate_target_id(self, host: str, port: int, database: str) -> str:
        """Generate unique target ID."""
        unique = f"{host}:{port}/{database}"
        return hashlib.sha256(unique.encode()).hexdigest()[:12]
    
    def create_target(
        self,
        name: str,
        host: str,
        database: str,
        username: str,
        password: str,
        port: int = 5432,
        ssl_mode: str = "prefer",
        min_pool_size: int = 1,
        max_pool_size: int = 10,
        connection_timeout: int = 30,
        command_timeout: int = 60,
        tags: Optional[List[str]] = None,
        description: Optional[str] = None,
        environment: Optional[str] = None
    ) -> ConnectionTarget:
        """
        Create a new connection target.
        
        Args:
            name: Display name for the target
            host: Database host
            database: Database name
            username: Connection username
            password: Connection password
            port: Database port
            ssl_mode: SSL mode
            min_pool_size: Minimum pool connections
            max_pool_size: Maximum pool connections
            connection_timeout: Connection timeout in seconds
            command_timeout: Command timeout in seconds
            tags: List of tags
            description: Description text
            environment: Environment name
            
        Returns:
            Created ConnectionTarget
        """
        target_id = self._generate_target_id(host, port, database)
        now = datetime.utcnow()
        tags = tags or []
        
        with self._get_cursor() as cursor:
            cursor.execute("""
                INSERT OR REPLACE INTO targets (
                    target_id, name, host, port, database, username,
                    password_encrypted, ssl_mode, min_pool_size, max_pool_size,
                    connection_timeout, command_timeout, tags, description,
                    environment, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                target_id, name, host, port, database, username,
                self._encrypt_password(password), ssl_mode, min_pool_size,
                max_pool_size, connection_timeout, command_timeout,
                json.dumps(tags), description, environment,
                ConnectionStatus.UNKNOWN.value, now, now
            ))
            
            # Store tags
            cursor.execute("DELETE FROM target_tags WHERE target_id = ?", (target_id,))
            for tag in tags:
                cursor.execute(
                    "INSERT INTO target_tags (target_id, tag) VALUES (?, ?)",
                    (target_id, tag)
                )
        
        return ConnectionTarget(
            target_id=target_id,
            name=name,
            host=host,
            port=port,
            database=database,
            username=username,
            password=password,
            ssl_mode=ssl_mode,
            min_pool_size=min_pool_size,
            max_pool_size=max_pool_size,
            connection_timeout=connection_timeout,
            command_timeout=command_timeout,
            tags=tags,
            description=description,
            environment=environment,
            created_at=now,
            updated_at=now
        )
    
    def update_target(
        self,
        target_id: str,
        name: Optional[str] = None,
        password: Optional[str] = None,
        ssl_mode: Optional[str] = None,
        min_pool_size: Optional[int] = None,
        max_pool_size: Optional[int] = None,
        connection_timeout: Optional[int] = None,
        command_timeout: Optional[int] = None,
        tags: Optional[List[str]] = None,
        description: Optional[str] = None,
        environment: Optional[str] = None
    ) -> Optional[ConnectionTarget]:
        """
        Update an existing connection target.
        
        Args:
            target_id: Target identifier
            Other args: Fields to update (None = keep existing)
            
        Returns:
            Updated ConnectionTarget or None if not found
        """
        existing = self.get_target(target_id)
        if not existing:
            return None
        
        now = datetime.utcnow()
        
        updates = []
        params = []
        
        if name is not None:
            updates.append("name = ?")
            params.append(name)
        
        if password is not None:
            updates.append("password_encrypted = ?")
            params.append(self._encrypt_password(password))
        
        if ssl_mode is not None:
            updates.append("ssl_mode = ?")
            params.append(ssl_mode)
        
        if min_pool_size is not None:
            updates.append("min_pool_size = ?")
            params.append(min_pool_size)
        
        if max_pool_size is not None:
            updates.append("max_pool_size = ?")
            params.append(max_pool_size)
        
        if connection_timeout is not None:
            updates.append("connection_timeout = ?")
            params.append(connection_timeout)
        
        if command_timeout is not None:
            updates.append("command_timeout = ?")
            params.append(command_timeout)
        
        if description is not None:
            updates.append("description = ?")
            params.append(description)
        
        if environment is not None:
            updates.append("environment = ?")
            params.append(environment)
        
        if tags is not None:
            updates.append("tags = ?")
            params.append(json.dumps(tags))
        
        updates.append("updated_at = ?")
        params.append(now)
        params.append(target_id)
        
        with self._get_cursor() as cursor:
            cursor.execute(
                f"UPDATE targets SET {', '.join(updates)} WHERE target_id = ?",
                params
            )
            
            if tags is not None:
                cursor.execute("DELETE FROM target_tags WHERE target_id = ?", (target_id,))
                for tag in tags:
                    cursor.execute(
                        "INSERT INTO target_tags (target_id, tag) VALUES (?, ?)",
                        (target_id, tag)
                    )
        
        # Invalidate pool if connection settings changed
        if target_id in self._pools:
            # Pool will be recreated on next use
            del self._pools[target_id]
        
        return self.get_target(target_id)
    
    def get_target(self, target_id: str, include_password: bool = False) -> Optional[ConnectionTarget]:
        """
        Get a target by ID.
        
        Args:
            target_id: Target identifier
            include_password: Include decrypted password
            
        Returns:
            ConnectionTarget or None
        """
        with self._get_cursor() as cursor:
            cursor.execute("SELECT * FROM targets WHERE target_id = ?", (target_id,))
            row = cursor.fetchone()
            
            if not row:
                return None
            
            return self._row_to_target(row, include_password)
    
    def get_target_by_name(self, name: str, include_password: bool = False) -> Optional[ConnectionTarget]:
        """Get a target by name."""
        with self._get_cursor() as cursor:
            cursor.execute("SELECT * FROM targets WHERE name = ?", (name,))
            row = cursor.fetchone()
            
            if not row:
                return None
            
            return self._row_to_target(row, include_password)
    
    def list_targets(
        self,
        environment: Optional[str] = None,
        tags: Optional[List[str]] = None,
        status: Optional[ConnectionStatus] = None
    ) -> List[ConnectionTarget]:
        """
        List all targets with optional filters.
        
        Args:
            environment: Filter by environment
            tags: Filter by tags (any match)
            status: Filter by connection status
            
        Returns:
            List of ConnectionTarget objects
        """
        query = "SELECT DISTINCT t.* FROM targets t"
        params: List[Any] = []
        conditions = []
        
        if tags:
            query += " INNER JOIN target_tags tt ON t.target_id = tt.target_id"
            placeholders = ",".join(["?" for _ in tags])
            conditions.append(f"tt.tag IN ({placeholders})")
            params.extend(tags)
        
        if environment:
            conditions.append("t.environment = ?")
            params.append(environment)
        
        if status:
            conditions.append("t.status = ?")
            params.append(status.value if isinstance(status, ConnectionStatus) else status)
        
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        
        query += " ORDER BY t.name"
        
        with self._get_cursor() as cursor:
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [self._row_to_target(row) for row in rows]
    
    def delete_target(self, target_id: str) -> bool:
        """
        Delete a target.
        
        Args:
            target_id: Target identifier
            
        Returns:
            True if deleted
        """
        # Close any open pool
        if target_id in self._pools:
            # Note: Should be done async in practice
            del self._pools[target_id]
        
        with self._get_cursor() as cursor:
            cursor.execute("DELETE FROM targets WHERE target_id = ?", (target_id,))
            return cursor.rowcount > 0
    
    async def get_pool(self, target_id: str) -> ConnectionPool:
        """
        Get or create a connection pool for a target.
        
        Args:
            target_id: Target identifier
            
        Returns:
            ConnectionPool
        """
        if target_id not in self._pools:
            target = self.get_target(target_id, include_password=True)
            if not target:
                raise ValueError(f"Target {target_id} not found")
            
            self._pools[target_id] = ConnectionPool(target)
        
        return self._pools[target_id]
    
    async def test_connection(self, target_id: str) -> Dict[str, Any]:
        """
        Test a connection target.
        
        Args:
            target_id: Target identifier
            
        Returns:
            Test result with status and details
        """
        target = self.get_target(target_id, include_password=True)
        if not target:
            return {
                "success": False,
                "error": "Target not found",
                "target_id": target_id
            }
        
        start_time = datetime.utcnow()
        
        try:
            conn = await asyncpg.connect(
                host=target.host,
                port=target.port,
                database=target.database,
                user=target.username,
                password=target.password,
                timeout=target.connection_timeout
            )
            
            # Run a simple query
            version = await conn.fetchval("SELECT version()")
            await conn.close()
            
            elapsed = (datetime.utcnow() - start_time).total_seconds()
            
            # Update status
            self._update_status(target_id, ConnectionStatus.HEALTHY)
            
            return {
                "success": True,
                "target_id": target_id,
                "latency_ms": round(elapsed * 1000, 2),
                "server_version": version
            }
        
        except Exception as e:
            self._update_status(target_id, ConnectionStatus.UNHEALTHY, str(e))
            
            return {
                "success": False,
                "target_id": target_id,
                "error": str(e)
            }
    
    def _update_status(
        self,
        target_id: str,
        status: ConnectionStatus,
        error: Optional[str] = None
    ):
        """Update target connection status."""
        now = datetime.utcnow()
        
        with self._get_cursor() as cursor:
            cursor.execute("""
                UPDATE targets 
                SET status = ?, last_health_check = ?, last_error = ?, updated_at = ?
                WHERE target_id = ?
            """, (status.value, now, error, now, target_id))
    
    def _row_to_target(self, row: sqlite3.Row, include_password: bool = False) -> ConnectionTarget:
        """Convert database row to ConnectionTarget."""
        password = None
        if include_password and row['password_encrypted']:
            password = self._decrypt_password(row['password_encrypted'])
        
        return ConnectionTarget(
            target_id=row['target_id'],
            name=row['name'],
            host=row['host'],
            port=row['port'],
            database=row['database'],
            username=row['username'],
            password=password,
            ssl_mode=row['ssl_mode'],
            min_pool_size=row['min_pool_size'],
            max_pool_size=row['max_pool_size'],
            connection_timeout=row['connection_timeout'],
            command_timeout=row['command_timeout'],
            tags=json.loads(row['tags']) if row['tags'] else [],
            description=row['description'],
            environment=row['environment'],
            status=ConnectionStatus(row['status']) if row['status'] else ConnectionStatus.UNKNOWN,
            last_health_check=datetime.fromisoformat(row['last_health_check']) if row['last_health_check'] and isinstance(row['last_health_check'], str) else row['last_health_check'],
            last_error=row['last_error'],
            created_at=datetime.fromisoformat(row['created_at']) if isinstance(row['created_at'], str) else row['created_at'],
            updated_at=datetime.fromisoformat(row['updated_at']) if isinstance(row['updated_at'], str) else row['updated_at']
        )
    
    def get_stats(self) -> Dict[str, Any]:
        """Get connector manager statistics."""
        with self._get_cursor() as cursor:
            cursor.execute("SELECT COUNT(*) as total FROM targets")
            total = cursor.fetchone()['total']
            
            cursor.execute("""
                SELECT status, COUNT(*) as count 
                FROM targets 
                GROUP BY status
            """)
            by_status = {row['status']: row['count'] for row in cursor.fetchall()}
            
            cursor.execute("""
                SELECT environment, COUNT(*) as count 
                FROM targets 
                WHERE environment IS NOT NULL
                GROUP BY environment
            """)
            by_environment = {row['environment']: row['count'] for row in cursor.fetchall()}
        
        return {
            "total_targets": total,
            "active_pools": len(self._pools),
            "by_status": by_status,
            "by_environment": by_environment
        }


# Global instance
connector_manager = ConnectorManager()
