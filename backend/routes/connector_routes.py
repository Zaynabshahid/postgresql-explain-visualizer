# backend/routes/connector_routes.py
"""
Connector Routes: API endpoints for multi-database connection management.
Implements the Multi-DB Connector Manager endpoints.
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional
from enum import Enum

router = APIRouter(prefix="/api/v1/targets", tags=["Connection Targets"])


# Request/Response Models
class CreateTargetRequest(BaseModel):
    """Request model for creating a connection target."""
    name: str = Field(..., description="Display name for the target")
    host: str = Field(..., description="Database host")
    port: int = Field(5432, description="Database port")
    database: str = Field(..., description="Database name")
    username: str = Field(..., description="Connection username")
    password: str = Field(..., description="Connection password")
    ssl_mode: str = Field("prefer", description="SSL mode")
    min_pool_size: int = Field(1, ge=1, le=20)
    max_pool_size: int = Field(10, ge=1, le=100)
    connection_timeout: int = Field(30, ge=1, le=300)
    command_timeout: int = Field(60, ge=1, le=600)
    tags: Optional[List[str]] = Field(default_factory=list)
    description: Optional[str] = None
    environment: Optional[str] = Field(None, description="dev, staging, production")


class UpdateTargetRequest(BaseModel):
    """Request model for updating a connection target."""
    name: Optional[str] = None
    password: Optional[str] = None
    ssl_mode: Optional[str] = None
    min_pool_size: Optional[int] = Field(None, ge=1, le=20)
    max_pool_size: Optional[int] = Field(None, ge=1, le=100)
    connection_timeout: Optional[int] = Field(None, ge=1, le=300)
    command_timeout: Optional[int] = Field(None, ge=1, le=600)
    tags: Optional[List[str]] = None
    description: Optional[str] = None
    environment: Optional[str] = None


class TargetResponse(BaseModel):
    """Response model for a connection target."""
    target_id: str
    name: str
    host: str
    port: int
    database: str
    username: str
    ssl_mode: str
    min_pool_size: int
    max_pool_size: int
    connection_timeout: int
    command_timeout: int
    tags: List[str]
    description: Optional[str]
    environment: Optional[str]
    status: str
    last_health_check: Optional[str]
    last_error: Optional[str]
    created_at: str
    updated_at: str


class TargetListResponse(BaseModel):
    """Response model for target listing."""
    targets: List[TargetResponse]
    total: int


class TestConnectionResponse(BaseModel):
    """Response model for connection test."""
    success: bool
    target_id: str
    latency_ms: Optional[float] = None
    server_version: Optional[str] = None
    error: Optional[str] = None


class TargetStatsResponse(BaseModel):
    """Response model for connector statistics."""
    total_targets: int
    active_pools: int
    by_status: Dict[str, int]
    by_environment: Dict[str, int]


# API Endpoints
@router.post("", response_model=TargetResponse)
async def create_target(request: CreateTargetRequest):
    """
    Create a new connection target.
    
    Stores the connection profile with encrypted credentials.
    """
    from services.connector_manager import connector_manager
    
    try:
        target = connector_manager.create_target(
            name=request.name,
            host=request.host,
            port=request.port,
            database=request.database,
            username=request.username,
            password=request.password,
            ssl_mode=request.ssl_mode,
            min_pool_size=request.min_pool_size,
            max_pool_size=request.max_pool_size,
            connection_timeout=request.connection_timeout,
            command_timeout=request.command_timeout,
            tags=request.tags,
            description=request.description,
            environment=request.environment
        )
        
        return _target_to_response(target)
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create target: {str(e)}")


# IMPORTANT: Static routes must come BEFORE dynamic /{target_id} routes
@router.get("/stats", response_model=TargetStatsResponse)
async def get_connector_stats():
    """
    Get connector manager statistics.
    """
    from services.connector_manager import connector_manager
    
    stats = connector_manager.get_stats()
    
    return TargetStatsResponse(**stats)


@router.put("/{target_id}", response_model=TargetResponse)
async def update_target(target_id: str, request: UpdateTargetRequest):
    """
    Update an existing connection target.
    
    Only provided fields are updated; others remain unchanged.
    """
    from services.connector_manager import connector_manager
    
    try:
        target = connector_manager.update_target(
            target_id=target_id,
            name=request.name,
            password=request.password,
            ssl_mode=request.ssl_mode,
            min_pool_size=request.min_pool_size,
            max_pool_size=request.max_pool_size,
            connection_timeout=request.connection_timeout,
            command_timeout=request.command_timeout,
            tags=request.tags,
            description=request.description,
            environment=request.environment
        )
        
        if not target:
            raise HTTPException(status_code=404, detail=f"Target {target_id} not found")
        
        return _target_to_response(target)
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update target: {str(e)}")


@router.get("/{target_id}", response_model=TargetResponse)
async def get_target(target_id: str):
    """
    Get a connection target by ID.
    
    Returns target configuration without the password.
    """
    from services.connector_manager import connector_manager
    
    target = connector_manager.get_target(target_id)
    if not target:
        raise HTTPException(status_code=404, detail=f"Target {target_id} not found")
    
    return _target_to_response(target)


@router.get("", response_model=TargetListResponse)
async def list_targets(
    environment: Optional[str] = None,
    tag: Optional[str] = None,
    status: Optional[str] = None
):
    """
    List all connection targets with optional filters.
    """
    from services.connector_manager import connector_manager, ConnectionStatus
    
    try:
        tags = [tag] if tag else None
        status_enum = ConnectionStatus(status) if status else None
        
        targets = connector_manager.list_targets(
            environment=environment,
            tags=tags,
            status=status_enum
        )
        
        return TargetListResponse(
            targets=[_target_to_response(t) for t in targets],
            total=len(targets)
        )
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list targets: {str(e)}")


@router.delete("/{target_id}")
async def delete_target(target_id: str):
    """
    Delete a connection target.
    
    Also closes any open connection pools.
    """
    from services.connector_manager import connector_manager
    
    deleted = connector_manager.delete_target(target_id)
    
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Target {target_id} not found")
    
    return {"message": f"Target {target_id} deleted successfully"}


@router.post("/{target_id}/test", response_model=TestConnectionResponse)
async def test_target_connection(target_id: str):
    """
    Test a connection target.
    
    Attempts to connect and run a simple query.
    """
    from services.connector_manager import connector_manager
    
    result = await connector_manager.test_connection(target_id)
    
    return TestConnectionResponse(**result)


@router.post("/{target_id}/explain")
async def run_explain_on_target(target_id: str, query: str = Query(..., description="Query to explain")):
    """
    Run EXPLAIN on a specific target.
    
    Executes EXPLAIN (FORMAT JSON) on the specified connection target.
    """
    from services.connector_manager import connector_manager
    import json
    
    target = connector_manager.get_target(target_id, include_password=True)
    if not target:
        raise HTTPException(status_code=404, detail=f"Target {target_id} not found")
    
    try:
        pool = await connector_manager.get_pool(target_id)
        conn = await pool.acquire()
        
        try:
            explain_sql = f"EXPLAIN (FORMAT JSON) {query}"
            async with conn.transaction():
                raw_plan = await conn.fetchval(explain_sql)
                await conn.execute("ROLLBACK")
            
            plan_data = json.loads(raw_plan)
            
            return {
                "target_id": target_id,
                "target_name": target.name,
                "query": query,
                "plan": plan_data
            }
        finally:
            await pool.release(conn)
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to run EXPLAIN: {str(e)}")


@router.get("/{target_id}/schema")
async def get_database_schema(target_id: str, schema: str = Query("public", description="Schema to browse")):
    """
    Get database schema information including tables and columns.
    """
    from services.connector_manager import connector_manager
    
    target = connector_manager.get_target(target_id, include_password=True)
    if not target:
        raise HTTPException(status_code=404, detail=f"Target {target_id} not found")
    
    try:
        pool = await connector_manager.get_pool(target_id)
        conn = await pool.acquire()
        
        try:
            # Get all tables in the schema
            tables_query = """
                SELECT 
                    t.table_name,
                    t.table_type,
                    pg_catalog.obj_description(pgc.oid, 'pg_class') as table_comment,
                    (SELECT count(*) FROM information_schema.columns c 
                     WHERE c.table_schema = t.table_schema AND c.table_name = t.table_name) as column_count
                FROM information_schema.tables t
                LEFT JOIN pg_catalog.pg_class pgc ON pgc.relname = t.table_name
                LEFT JOIN pg_catalog.pg_namespace pgn ON pgn.oid = pgc.relnamespace AND pgn.nspname = t.table_schema
                WHERE t.table_schema = $1
                ORDER BY t.table_name
            """
            tables = await conn.fetch(tables_query, schema)
            
            # Get all columns for all tables in the schema
            columns_query = """
                SELECT 
                    c.table_name,
                    c.column_name,
                    c.data_type,
                    c.is_nullable,
                    c.column_default,
                    c.ordinal_position,
                    pg_catalog.col_description(
                        (SELECT oid FROM pg_catalog.pg_class WHERE relname = c.table_name 
                         AND relnamespace = (SELECT oid FROM pg_catalog.pg_namespace WHERE nspname = c.table_schema)),
                        c.ordinal_position
                    ) as column_comment
                FROM information_schema.columns c
                WHERE c.table_schema = $1
                ORDER BY c.table_name, c.ordinal_position
            """
            columns = await conn.fetch(columns_query, schema)
            
            # Get indexes
            indexes_query = """
                SELECT 
                    t.relname as table_name,
                    i.relname as index_name,
                    ix.indisunique as is_unique,
                    ix.indisprimary as is_primary,
                    array_agg(a.attname ORDER BY array_position(ix.indkey, a.attnum)) as columns
                FROM pg_index ix
                JOIN pg_class t ON t.oid = ix.indrelid
                JOIN pg_class i ON i.oid = ix.indexrelid
                JOIN pg_namespace n ON n.oid = t.relnamespace
                JOIN pg_attribute a ON a.attrelid = t.oid AND a.attnum = ANY(ix.indkey)
                WHERE n.nspname = $1
                GROUP BY t.relname, i.relname, ix.indisunique, ix.indisprimary
                ORDER BY t.relname, i.relname
            """
            indexes = await conn.fetch(indexes_query, schema)
            
            # Organize data by table
            tables_data = []
            columns_by_table = {}
            indexes_by_table = {}
            
            for col in columns:
                table_name = col['table_name']
                if table_name not in columns_by_table:
                    columns_by_table[table_name] = []
                columns_by_table[table_name].append({
                    'name': col['column_name'],
                    'type': col['data_type'],
                    'nullable': col['is_nullable'] == 'YES',
                    'default': col['column_default'],
                    'comment': col['column_comment']
                })
            
            for idx in indexes:
                table_name = idx['table_name']
                if table_name not in indexes_by_table:
                    indexes_by_table[table_name] = []
                indexes_by_table[table_name].append({
                    'name': idx['index_name'],
                    'columns': idx['columns'],
                    'is_unique': idx['is_unique'],
                    'is_primary': idx['is_primary']
                })
            
            for table in tables:
                table_name = table['table_name']
                tables_data.append({
                    'name': table_name,
                    'type': table['table_type'],
                    'comment': table['table_comment'],
                    'column_count': table['column_count'],
                    'columns': columns_by_table.get(table_name, []),
                    'indexes': indexes_by_table.get(table_name, [])
                })
            
            return {
                "target_id": target_id,
                "target_name": target.name,
                "database": target.database,
                "schema": schema,
                "tables": tables_data,
                "table_count": len(tables_data)
            }
        finally:
            await pool.release(conn)
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get schema: {str(e)}")


@router.get("/{target_id}/schemas")
async def list_schemas(target_id: str):
    """
    List all schemas in the database.
    """
    from services.connector_manager import connector_manager
    
    target = connector_manager.get_target(target_id, include_password=True)
    if not target:
        raise HTTPException(status_code=404, detail=f"Target {target_id} not found")
    
    try:
        pool = await connector_manager.get_pool(target_id)
        conn = await pool.acquire()
        
        try:
            schemas_query = """
                SELECT schema_name 
                FROM information_schema.schemata
                WHERE schema_name NOT IN ('pg_catalog', 'information_schema', 'pg_toast')
                ORDER BY schema_name
            """
            schemas = await conn.fetch(schemas_query)
            
            return {
                "target_id": target_id,
                "schemas": [s['schema_name'] for s in schemas]
            }
        finally:
            await pool.release(conn)
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list schemas: {str(e)}")


# Helper functions
def _target_to_response(target) -> TargetResponse:
    """Convert a ConnectionTarget to a TargetResponse."""
    return TargetResponse(
        target_id=target.target_id,
        name=target.name,
        host=target.host,
        port=target.port,
        database=target.database,
        username=target.username,
        ssl_mode=target.ssl_mode,
        min_pool_size=target.min_pool_size,
        max_pool_size=target.max_pool_size,
        connection_timeout=target.connection_timeout,
        command_timeout=target.command_timeout,
        tags=target.tags,
        description=target.description,
        environment=target.environment,
        status=target.status.value if hasattr(target.status, 'value') else target.status,
        last_health_check=target.last_health_check.isoformat() if target.last_health_check else None,
        last_error=target.last_error,
        created_at=target.created_at.isoformat(),
        updated_at=target.updated_at.isoformat()
    )
