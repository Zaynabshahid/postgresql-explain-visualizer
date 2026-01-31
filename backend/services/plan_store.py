# backend/services/plan_store.py
"""
Plan Store & Index: Database schema and storage for plans, fingerprints, and provenance.
Provides persistent storage with SQLite/PostgreSQL support.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import json
import os
import sqlite3
import threading
from contextlib import contextmanager

from pydantic import BaseModel, Field


class StoredPlanRecord(BaseModel):
    """Model for a stored plan record."""
    plan_id: str
    fingerprint: str
    query_text: Optional[str] = None
    query_hash: Optional[str] = None
    normalized_plan: Dict[str, Any]
    raw_plan: Optional[Dict[str, Any]] = None
    
    # Metrics
    total_cost: float = 0.0
    execution_time: Optional[float] = None
    planning_time: Optional[float] = None
    node_count: int = 0
    
    # Provenance
    server_id: Optional[str] = None
    database_name: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None


class PlanStore:
    """
    Persistent storage for execution plans with indexing.
    Uses SQLite by default, can be configured for PostgreSQL.
    """
    
    def __init__(self, db_path: str = "plans.db"):
        self.db_path = db_path
        self._local = threading.local()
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
            # Main plans table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS plans (
                    plan_id TEXT PRIMARY KEY,
                    fingerprint TEXT NOT NULL,
                    query_text TEXT,
                    query_hash TEXT,
                    normalized_plan TEXT NOT NULL,
                    raw_plan TEXT,
                    total_cost REAL DEFAULT 0.0,
                    execution_time REAL,
                    planning_time REAL,
                    node_count INTEGER DEFAULT 0,
                    server_id TEXT,
                    database_name TEXT,
                    tags TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP
                )
            """)
            
            # Fingerprint index
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_plans_fingerprint 
                ON plans(fingerprint)
            """)
            
            # Query hash index
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_plans_query_hash 
                ON plans(query_hash)
            """)
            
            # Server index
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_plans_server_id 
                ON plans(server_id)
            """)
            
            # Timestamp index for cleanup
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_plans_created_at 
                ON plans(created_at)
            """)
            
            # Expiry index for TTL
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_plans_expires_at 
                ON plans(expires_at)
            """)
            
            # Tags table for efficient tag-based queries
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS plan_tags (
                    plan_id TEXT NOT NULL,
                    tag TEXT NOT NULL,
                    PRIMARY KEY (plan_id, tag),
                    FOREIGN KEY (plan_id) REFERENCES plans(plan_id) ON DELETE CASCADE
                )
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_plan_tags_tag 
                ON plan_tags(tag)
            """)
    
    def store(
        self,
        plan_id: str,
        fingerprint: str,
        normalized_plan: Dict[str, Any],
        query_text: Optional[str] = None,
        query_hash: Optional[str] = None,
        raw_plan: Optional[Dict[str, Any]] = None,
        total_cost: float = 0.0,
        execution_time: Optional[float] = None,
        planning_time: Optional[float] = None,
        node_count: int = 0,
        server_id: Optional[str] = None,
        database_name: Optional[str] = None,
        tags: Optional[List[str]] = None,
        ttl_seconds: Optional[int] = None
    ) -> StoredPlanRecord:
        """
        Store a plan in the database.
        
        Args:
            plan_id: Unique plan identifier
            fingerprint: Structural fingerprint
            normalized_plan: Normalized plan data
            query_text: Original query text
            query_hash: Hash of normalized query
            raw_plan: Original raw plan JSON
            total_cost: Plan total cost
            execution_time: Actual execution time
            planning_time: Planning time
            node_count: Number of nodes in plan
            server_id: Source server identifier
            database_name: Source database name
            tags: List of tags
            ttl_seconds: Time-to-live in seconds
            
        Returns:
            StoredPlanRecord: The stored plan record
        """
        now = datetime.utcnow()
        expires_at = None
        if ttl_seconds:
            expires_at = now + timedelta(seconds=ttl_seconds)
        
        tags = tags or []
        
        with self._get_cursor() as cursor:
            cursor.execute("""
                INSERT OR REPLACE INTO plans (
                    plan_id, fingerprint, query_text, query_hash,
                    normalized_plan, raw_plan, total_cost, execution_time,
                    planning_time, node_count, server_id, database_name,
                    tags, created_at, updated_at, expires_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                plan_id, fingerprint, query_text, query_hash,
                json.dumps(normalized_plan), 
                json.dumps(raw_plan) if raw_plan else None,
                total_cost, execution_time, planning_time, node_count,
                server_id, database_name, json.dumps(tags),
                now, now, expires_at
            ))
            
            # Store tags
            cursor.execute("DELETE FROM plan_tags WHERE plan_id = ?", (plan_id,))
            for tag in tags:
                cursor.execute(
                    "INSERT INTO plan_tags (plan_id, tag) VALUES (?, ?)",
                    (plan_id, tag)
                )
        
        return StoredPlanRecord(
            plan_id=plan_id,
            fingerprint=fingerprint,
            query_text=query_text,
            query_hash=query_hash,
            normalized_plan=normalized_plan,
            raw_plan=raw_plan,
            total_cost=total_cost,
            execution_time=execution_time,
            planning_time=planning_time,
            node_count=node_count,
            server_id=server_id,
            database_name=database_name,
            tags=tags,
            created_at=now,
            updated_at=now,
            expires_at=expires_at
        )
    
    def get(self, plan_id: str) -> Optional[StoredPlanRecord]:
        """
        Retrieve a plan by ID.
        
        Args:
            plan_id: Plan identifier
            
        Returns:
            StoredPlanRecord or None if not found
        """
        with self._get_cursor() as cursor:
            cursor.execute(
                "SELECT * FROM plans WHERE plan_id = ?",
                (plan_id,)
            )
            row = cursor.fetchone()
            
            if not row:
                return None
            
            # Check expiry
            if row['expires_at']:
                expires_at = datetime.fromisoformat(row['expires_at']) if isinstance(row['expires_at'], str) else row['expires_at']
                if expires_at < datetime.utcnow():
                    self.delete(plan_id)
                    return None
            
            return self._row_to_record(row)
    
    def get_by_fingerprint(self, fingerprint: str) -> List[StoredPlanRecord]:
        """Get all plans with a given fingerprint."""
        with self._get_cursor() as cursor:
            cursor.execute(
                "SELECT * FROM plans WHERE fingerprint = ? ORDER BY created_at DESC",
                (fingerprint,)
            )
            rows = cursor.fetchall()
            return [self._row_to_record(row) for row in rows]
    
    def get_by_query_hash(self, query_hash: str) -> List[StoredPlanRecord]:
        """Get all plans for a given query hash."""
        with self._get_cursor() as cursor:
            cursor.execute(
                "SELECT * FROM plans WHERE query_hash = ? ORDER BY created_at DESC",
                (query_hash,)
            )
            rows = cursor.fetchall()
            return [self._row_to_record(row) for row in rows]
    
    def get_by_server(self, server_id: str, limit: int = 100) -> List[StoredPlanRecord]:
        """Get plans from a specific server."""
        with self._get_cursor() as cursor:
            cursor.execute(
                "SELECT * FROM plans WHERE server_id = ? ORDER BY created_at DESC LIMIT ?",
                (server_id, limit)
            )
            rows = cursor.fetchall()
            return [self._row_to_record(row) for row in rows]
    
    def get_by_tag(self, tag: str, limit: int = 100) -> List[StoredPlanRecord]:
        """Get plans with a specific tag."""
        with self._get_cursor() as cursor:
            cursor.execute("""
                SELECT p.* FROM plans p
                INNER JOIN plan_tags t ON p.plan_id = t.plan_id
                WHERE t.tag = ?
                ORDER BY p.created_at DESC
                LIMIT ?
            """, (tag, limit))
            rows = cursor.fetchall()
            return [self._row_to_record(row) for row in rows]
    
    def list_plans(
        self,
        limit: int = 100,
        offset: int = 0,
        server_id: Optional[str] = None,
        database_name: Optional[str] = None,
        tags: Optional[List[str]] = None,
        since: Optional[datetime] = None,
        until: Optional[datetime] = None
    ) -> List[StoredPlanRecord]:
        """
        List plans with optional filters.
        
        Args:
            limit: Maximum number of results
            offset: Offset for pagination
            server_id: Filter by server
            database_name: Filter by database
            tags: Filter by tags (any match)
            since: Filter by created_at >= since
            until: Filter by created_at <= until
            
        Returns:
            List of matching plan records
        """
        query = "SELECT DISTINCT p.* FROM plans p"
        params: List[Any] = []
        conditions = []
        
        if tags:
            query += " INNER JOIN plan_tags t ON p.plan_id = t.plan_id"
            placeholders = ",".join(["?" for _ in tags])
            conditions.append(f"t.tag IN ({placeholders})")
            params.extend(tags)
        
        if server_id:
            conditions.append("p.server_id = ?")
            params.append(server_id)
        
        if database_name:
            conditions.append("p.database_name = ?")
            params.append(database_name)
        
        if since:
            conditions.append("p.created_at >= ?")
            params.append(since)
        
        if until:
            conditions.append("p.created_at <= ?")
            params.append(until)
        
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        
        query += " ORDER BY p.created_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        with self._get_cursor() as cursor:
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [self._row_to_record(row) for row in rows]
    
    def delete(self, plan_id: str) -> bool:
        """Delete a plan by ID."""
        with self._get_cursor() as cursor:
            cursor.execute("DELETE FROM plans WHERE plan_id = ?", (plan_id,))
            return cursor.rowcount > 0
    
    def cleanup_expired(self) -> int:
        """Remove all expired plans."""
        now = datetime.utcnow()
        with self._get_cursor() as cursor:
            cursor.execute(
                "DELETE FROM plans WHERE expires_at IS NOT NULL AND expires_at < ?",
                (now,)
            )
            return cursor.rowcount
    
    def get_stats(self) -> Dict[str, Any]:
        """Get storage statistics."""
        with self._get_cursor() as cursor:
            cursor.execute("SELECT COUNT(*) as total FROM plans")
            total = cursor.fetchone()['total']
            
            cursor.execute("SELECT COUNT(DISTINCT fingerprint) as unique_fingerprints FROM plans")
            unique_fingerprints = cursor.fetchone()['unique_fingerprints']
            
            cursor.execute("SELECT COUNT(DISTINCT server_id) as servers FROM plans WHERE server_id IS NOT NULL")
            servers = cursor.fetchone()['servers']
            
            cursor.execute("SELECT COUNT(DISTINCT tag) as tags FROM plan_tags")
            tags = cursor.fetchone()['tags']
            
            cursor.execute("""
                SELECT server_id, COUNT(*) as count 
                FROM plans 
                WHERE server_id IS NOT NULL 
                GROUP BY server_id 
                ORDER BY count DESC 
                LIMIT 10
            """)
            top_servers = [dict(row) for row in cursor.fetchall()]
            
            cursor.execute("""
                SELECT tag, COUNT(*) as count 
                FROM plan_tags 
                GROUP BY tag 
                ORDER BY count DESC 
                LIMIT 10
            """)
            top_tags = [dict(row) for row in cursor.fetchall()]
        
        return {
            "total_plans": total,
            "unique_fingerprints": unique_fingerprints,
            "unique_servers": servers,
            "unique_tags": tags,
            "top_servers": top_servers,
            "top_tags": top_tags
        }
    
    def _row_to_record(self, row: sqlite3.Row) -> StoredPlanRecord:
        """Convert a database row to a StoredPlanRecord."""
        return StoredPlanRecord(
            plan_id=row['plan_id'],
            fingerprint=row['fingerprint'],
            query_text=row['query_text'],
            query_hash=row['query_hash'],
            normalized_plan=json.loads(row['normalized_plan']),
            raw_plan=json.loads(row['raw_plan']) if row['raw_plan'] else None,
            total_cost=row['total_cost'],
            execution_time=row['execution_time'],
            planning_time=row['planning_time'],
            node_count=row['node_count'],
            server_id=row['server_id'],
            database_name=row['database_name'],
            tags=json.loads(row['tags']) if row['tags'] else [],
            created_at=datetime.fromisoformat(row['created_at']) if isinstance(row['created_at'], str) else row['created_at'],
            updated_at=datetime.fromisoformat(row['updated_at']) if isinstance(row['updated_at'], str) else row['updated_at'],
            expires_at=datetime.fromisoformat(row['expires_at']) if row['expires_at'] and isinstance(row['expires_at'], str) else row['expires_at']
        )


# Global instance
plan_store = PlanStore()
